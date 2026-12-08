FeatureScript 3070;
import(path : "onshape/std/geometry.fs", version : "3070.0");

// Screenshot reconstruction. Dimensions are explicit benchmark assumptions.
// X nose-to-tail, Y span, Z up. No flightworthiness claim.
function named(context is Context, entities is Query, name is string, c is Color)
{
    setAttribute(context,{"entities":entities,"name":"componentName","attribute":name});
    setAttribute(context,{"entities":entities,"name":"componentAppearance","attribute":c});
    setProperty(context, { "entities" : entities, "propertyType" : PropertyType.NAME, "value" : name });
    setProperty(context, { "entities" : entities, "propertyType" : PropertyType.APPEARANCE, "value" : c });
}

function fuselage(context is Context, id is Id, L, widthScale, heightScale,saddleRise)
{
    // Normalized x, half-width, half-height, vertical center.
    const stations = [[0, 0.001, 0.001, -0.035], [0.045, 0.035, 0.032, -0.02],
        [0.13, 0.093, 0.073, 0], [0.26, 0.137, 0.105, 0.012],
        [0.42, 0.15, 0.113, 0.015], [0.60, 0.144, 0.103, 0.018],
        [0.76, 0.107, 0.073, 0.025], [0.9, 0.061, 0.044, 0.031],
        [0.985, 0.024, 0.024, 0.035], [1.0, 0.007, 0.01, 0.035]];
    var profiles = [];
    for (var i = 0; i < size(stations); i += 1)
    {
        const s = stations[i];
        const lift=(i==4||i==5)?saddleRise/(2*heightScale):(i==3?0.65*saddleRise/(2*heightScale):0);
        const sid = id + ("section" ~ i);
        var sk = newSketchOnPlane(context, sid, { "sketchPlane" : plane(vector(s[0] * L, 0 * meter, (s[3]+lift) * L), vector(1, 0, 0), vector(0, 1, 0)) });
        skEllipse(sk, "ellipse", { "center" : vector(0, 0) * meter, "majorAxis" : vector(1, 0), "majorRadius" : s[1] * L, "minorRadius" : (s[2]+lift) * L });
        skSolve(sk);
        profiles = append(profiles, qSketchRegion(sid));
    }
    opLoft(context, id + "loft", { "profileSubqueries" : profiles, "bodyType" : ToolBodyType.SOLID });
    // Preserve section parameterization while varying width. The initial
    // per-section radius edit failed with LOFT_INVALID at widthScale=0.8.
    opTransform(context, id + "widthTransform", { "bodies" : qCreatedBy(id + "loft", EntityType.BODY),
        "transform" : transform(matrix([[1, 0, 0], [0, widthScale, 0], [0, 0, heightScale]]), vector(0, 0, 0) * meter) });
    return qCreatedBy(id + "loft", EntityType.BODY);
}

function clipped(context is Context, id is Id, stock is Query, envelope is Query)
{
    opPattern(context, id + "copy", { "entities" : envelope, "transforms" : [identityTransform()], "instanceNames" : ["copy"] });
    const copy = qCreatedBy(id + "copy", EntityType.BODY);
    opBoolean(context, id + "intersect", { "tools" : qUnion([stock, copy]), "operationType" : BooleanOperationType.INTERSECTION });
    return qCreatedBy(id + "intersect", EntityType.BODY);
}

function slab(context is Context, id is Id, low is Vector, high is Vector)
{
    fCuboid(context, id, { "corner1" : low, "corner2" : high });
    return qCreatedBy(id, EntityType.BODY);
}

function aircraftFrame(context is Context, id is Id, hull is Query, x, thickness, rim, primary is boolean, L)
{
    const blank = slab(context, id + "blank", vector(x - thickness / 2, -L, -L), vector(x + thickness / 2, L, L));
    const body = clipped(context, id + "clip", blank, hull);
    const bounds = evBox3d(context, { "topology" : body, "tight" : true });
    const center = (bounds.minCorner + bounds.maxCorner) / 2;
    const ry = (bounds.maxCorner[1] - bounds.minCorner[1]) / 2 - rim;
    const rz = (bounds.maxCorner[2] - bounds.minCorner[2]) / 2 - rim;
    const sid = id + "aperture";
    var sk = newSketchOnPlane(context, sid, { "sketchPlane" : plane(vector(x - thickness, 0 * meter, center[2]), vector(1, 0, 0), vector(0, 1, 0)) });
    // The two primary bulkheads retain a central vertical web between two holes.
    if (primary)
    {
        for (var sign in [-1, 1])
            skEllipse(sk, "hole" ~ sign, { "center" : vector(sign * ry * 0.52, 0 * meter), "majorAxis" : vector(0, 1), "majorRadius" : rz * 0.85, "minorRadius" : ry * 0.36 });
    }
    else
        skEllipse(sk, "hole", { "center" : vector(0, 0) * meter, "majorAxis" : vector(1, 0), "majorRadius" : ry, "minorRadius" : rz });
    skSolve(sk);
    opExtrude(context, id + "cutTool", { "entities" : qSketchRegion(sid), "direction" : vector(1, 0, 0), "endBound" : BoundingType.BLIND, "endDepth" : 2 * thickness });
    opBoolean(context, id + "cut", { "targets" : body, "tools" : qCreatedBy(id + "cutTool", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
    return body;
}

// Integral double-sided orthogrid ribs for the two primary bulkheads.
function bulkheadGridRib(context is Context,id is Id,hull is Query,x,p,vertical is boolean,L,d is map)
{
    const halfWeb=2*d.web;
    const halfDepth=halfWeb+d.gridDepth;
    const t=d.gridThickness;
    // Simple constant-thickness blade: no cap and no widened rib foot.
    const low=vertical?vector(x-halfDepth,p-t/2,-L):vector(x-halfDepth,-L,p-t/2);
    const high=vertical?vector(x+halfDepth,p+t/2,L):vector(x+halfDepth,L,p+t/2);
    const blade=slab(context,id+"blade",low,high);
    return clipped(context,id+"trim",blade,hull);
}

function primaryBulkheadGrid(context is Context,id is Id,frame is Query,hull is Query,x,L,d is map,index)
{
    const bounds=evBox3d(context,{"topology":frame,"tight":true});
    const cy=(bounds.minCorner[1]+bounds.maxCorner[1])/2;
    const cz=(bounds.minCorner[2]+bounds.maxCorner[2])/2;
    const ry=(bounds.maxCorner[1]-bounds.minCorner[1])/2;
    const rz=(bounds.maxCorner[2]-bounds.minCorner[2])/2;
    var members=[frame];var positions=[];
    for(var i=0;i<d.gridColumns;i+=1)
    {
        const p=cy+ry*(-0.65+1.3*i/(d.gridColumns-1));
        members=append(members,bulkheadGridRib(context,id+("vertical"~i),hull,x,p,true,L,d));
        positions=append(positions,{"direction":"vertical","coordinate":p});
    }
    for(var i=0;i<d.gridRows;i+=1)
    {
        const p=cz+rz*(-0.60+1.2*i/(d.gridRows-1));
        members=append(members,bulkheadGridRib(context,id+("horizontal"~i),hull,x,p,false,L,d));
        positions=append(positions,{"direction":"horizontal","coordinate":p});
    }
    opBoolean(context,id+"integralUnion",{"tools":qUnion(members),"operationType":BooleanOperationType.UNION});
    // Protect the complete original apertures, through the simple blade ribs.
    // Raised continuous collars connect the trimmed rib ends around each hole.
    const holeY=(ry-0.017*L)*0.36*d.openingScale;
    const holeZ=(rz-0.017*L)*0.85*d.openingScale;
    const depth=2*d.web+d.gridDepth;
    for(var side in [-1,1]) {
        const cid=id+("collar"~side);
        const center=vector(cy+side*(ry-0.017*L)*0.52,cz);
        var collar=newSketchOnPlane(context,cid+"profile",{"sketchPlane":plane(vector(x-depth,0*meter,0*meter),vector(1,0,0),vector(0,1,0))});
        skEllipse(collar,"outer",{"center":center,"majorAxis":vector(0,1),"majorRadius":holeZ+0.012*meter,"minorRadius":holeY+0.012*meter});
        skSolve(collar);
        opExtrude(context,cid+"blank",{"entities":qSketchRegion(cid+"profile"),"direction":vector(1,0,0),"endBound":BoundingType.BLIND,"endDepth":2*depth});
        const collarBody=clipped(context,cid+"fit",qCreatedBy(cid+"blank",EntityType.BODY),hull);
        opBoolean(context,cid+"join",{"tools":qUnion([qUnion(members),collarBody]),"operationType":BooleanOperationType.UNION});
        members=append(members,collarBody);
        var opening=newSketchOnPlane(context,cid+"keepout",{"sketchPlane":plane(vector(x-depth-0.001*meter,0*meter,0*meter),vector(1,0,0),vector(0,1,0))});
        skEllipse(opening,"clear",{"center":center,"majorAxis":vector(0,1),"majorRadius":holeZ,"minorRadius":holeY});
        skSolve(opening);
        opExtrude(context,cid+"tool",{"entities":qSketchRegion(cid+"keepout"),"direction":vector(1,0,0),"endBound":BoundingType.BLIND,"endDepth":2*depth+0.002*meter});
        opBoolean(context,cid+"clear",{"targets":qUnion(members),"tools":qCreatedBy(cid+"tool",EntityType.BODY),"operationType":BooleanOperationType.SUBTRACTION});
    }
    const result=qBodyType(qUnion(members),BodyType.SOLID);
    if(size(evaluateQuery(context,result))!=1)throw regenError("Bulkhead grid must connect to the parent frame as one solid");
    const sharp=qSubtraction(qOwnedByBody(result,EntityType.EDGE),qEdgeConvexityTypeFilter(qOwnedByBody(result,EntityType.EDGE),EdgeConvexityType.SMOOTH));
    const before=size(evaluateQuery(context,sharp));
    opFillet(context,id+"allEdgeRounds",{"entities":sharp,"radius":d.gridFillet,"smoothCorners":true});
    const after=size(evaluateQuery(context,qSubtraction(qOwnedByBody(result,EntityType.EDGE),qEdgeConvexityTypeFilter(qOwnedByBody(result,EntityType.EDGE),EdgeConvexityType.SMOOTH))));
    setAttribute(context,{"entities":result,"name":"ribFinish","attribute":{"section":"5 mm simple blade; no caps","radius_mm":d.gridFillet/millimeter,"sharpEdgesBefore":before,"sharpEdgesAfter":after}});
    named(context,result,"PRIMARY BULKHEAD "~index~" - integral rib grid",color(0.92,0.46,0.12));
    setAttribute(context,{"entities":result,"name":"bulkheadGrid","attribute":{"bulkhead":index,"columns":d.gridColumns,"rows":d.gridRows,"station":x,"ribThickness":d.gridThickness,"projectionEachSide":d.gridDepth,"rootFillet":d.gridFillet,"positions":positions}});
}


// Functional rule: BOTH named access volumes must remain clear after all detail.
// The projection depth controls both the construction and the required clear span.
function openingIntrusion(context is Context,id is Id,part is Query,intent is map) {
    var rows=[];
    for(var side in [-1,1]) {
        const cid=id+("side"~side);
        var sk=newSketchOnPlane(context,cid+"sketch",{"sketchPlane":plane(vector(intent.x-intent.depth,0*meter,0*meter),vector(1,0,0),vector(0,1,0))});
        skEllipse(sk,"requiredAccess",{"center":vector(intent.cy+side*intent.centerY,intent.cz),"majorAxis":vector(0,1),"majorRadius":intent.rz,"minorRadius":intent.ry});skSolve(sk);
        opExtrude(context,cid+"probe",{"entities":qSketchRegion(cid+"sketch"),"direction":vector(1,0,0),"endBound":BoundingType.BLIND,"endDepth":2*intent.depth});
        const probe=qCreatedBy(cid+"probe",EntityType.BODY);
        opBoolean(context,cid+"measure",{"tools":qUnion([part,probe]),"operationType":BooleanOperationType.INTERSECTION,"keepTools":true});
        const overlap=qCreatedBy(cid+"measure",EntityType.BODY);
        const volume=evVolume(context,{"entities":overlap})/millimeter^3;
        rows=append(rows,{"side":side,"intrusion_mm3":volume});
        opDeleteBodies(context,cid+"cleanup",{"entities":qUnion([probe,overlap])});
    }
    return rows;
}
annotation {"Feature Type Name":"Bulkhead - flush rounded ribs"}
export const bulkheadRuleDemo=defineFeature(function(context is Context,id is Id,d is map)
    precondition {
        annotation {"Name":"Vertical grid ribs"} isInteger(d.gridColumns,{(unitless):[3,5,9]} as IntegerBoundSpec);
        annotation {"Name":"Horizontal grid ribs"} isInteger(d.gridRows,{(unitless):[3,4,8]} as IntegerBoundSpec);
        annotation {"Name":"Access opening scale"} isReal(d.openingScale,{(unitless):[1,1,1.15]} as RealBoundSpec);
        annotation {"Name":"OML cap depth (ribs flush)"} isLength(d.capDepth,{(meter):[0.035,0.055,0.10]} as LengthBoundSpec);
        annotation {"Name":"Inject forbidden bridge (test only)"} isInteger(d.injectBridge,{(unitless):[0,0,1]} as IntegerBoundSpec);
        annotation {"Name":"Enforce access rule"} isInteger(d.enforceRule,{(unitless):[0,1,1]} as IntegerBoundSpec);
    }
    {
        const L=7.8*meter;const x=.60*L;
        d.web=.004*meter;d.gridThickness=.005*meter;d.gridFillet=.001*meter;
        // One shared cap-depth parameter makes rib tips and collars flush on both faces.
        d.gridDepth=d.capDepth/2-2*d.web;
        const hull=fuselage(context,id+"hull",L,.65,.60,.015);
        const web=aircraftFrame(context,id+"web",hull,x,4*d.web,.017*L,true,L);
        const flange=aircraftFrame(context,id+"flange",hull,x,d.capDepth,.004*L,false,L);
        opBoolean(context,id+"frameUnion",{"tools":qUnion([web,flange]),"operationType":BooleanOperationType.UNION});
        const frame=qUnion([web,flange]);
        const edges=qEdgeConvexityTypeFilter(qCreatedBy(id+"frameUnion",EntityType.EDGE),EdgeConvexityType.CONCAVE);
        // Apply all rounds after the complete web, collar and rib union.
        const bounds=evBox3d(context,{"topology":frame,"tight":true});
        const cy=(bounds.minCorner[1]+bounds.maxCorner[1])/2;const cz=(bounds.minCorner[2]+bounds.maxCorner[2])/2;
        const ry=(bounds.maxCorner[1]-bounds.minCorner[1])/2;const rz=(bounds.maxCorner[2]-bounds.minCorner[2])/2;
        const intent={"x":x,"cy":cy,"cz":cz,"centerY":(ry-.017*L)*.52,"ry":(ry-.017*L)*.36*d.openingScale,"rz":(rz-.017*L)*.85*d.openingScale,"depth":2*d.web+d.gridDepth+.002*meter};
        primaryBulkheadGrid(context,id+"grid",frame,hull,x,L,d,2);
        var part=qUnion(evaluateQuery(context,qHasAttributeWithValue(qEverything(EntityType.BODY),"componentName","PRIMARY BULKHEAD 2 - integral rib grid")));
        if(d.injectBridge==1) {
            const stock=slab(context,id+"forbiddenBridge",vector(x-2*d.web,cy,cz-.005*meter),vector(x+2*d.web,cy+ry,cz+.005*meter));
            const bridge=clipped(context,id+"bridgeFit",stock,hull);
            opBoolean(context,id+"addForbiddenBridge",{"tools":qUnion([part,bridge]),"operationType":BooleanOperationType.UNION});
            part=qUnion([part,bridge]);
        }
        if(size(evaluateQuery(context,qBodyType(part,BodyType.SOLID)))!=1)throw regenError("Bulkhead must remain one connected solid");
        const finishedBounds=evBox3d(context,{"topology":part,"tight":true});
        const frontError=abs(finishedBounds.minCorner[0]-(x-d.capDepth/2));
        const backError=abs(finishedBounds.maxCorner[0]-(x+d.capDepth/2));
        if(frontError>0.001*millimeter||backError>0.001*millimeter)throw regenError("FLUSH RULE FAILED: rib/collar tips must share OML cap planes");
        setAttribute(context,{"entities":part,"name":"flushRule","attribute":{"capDepth_mm":d.capDepth/millimeter,"projectionPerFace_mm":d.gridDepth/millimeter,"frontPlaneError_mm":frontError/millimeter,"backPlaneError_mm":backError/millimeter}});
        const checks=openingIntrusion(context,id+"finalAccessCheck",part,intent);
        for(var check in checks)if(d.enforceRule==1&&check.intrusion_mm3>.01)
            throw regenError("ACCESS RULE FAILED: opening side "~check.side~" contains "~check.intrusion_mm3~" mm3 of forbidden material",["injectBridge"]);
        named(context,part,d.injectBridge==1?"FAILURE CONTROL - obstructed access":"Primary bulkhead - flush rounded ribs - protected access",d.injectBridge==1?color(.8,.15,.12):color(.92,.46,.12));
        setAttribute(context,{"entities":part,"name":"accessIntent","attribute":intent});
        setAttribute(context,{"entities":part,"name":"accessRuleResult","attribute":{"checks":checks,"enforced":d.enforceRule,"columns":d.gridColumns,"rows":d.gridRows,"openingScale":d.openingScale,"projection_mm":d.gridDepth/millimeter}});
        opDeleteBodies(context,id+"cleanup",{"entities":qUnion([hull,qBodyType(qEverything(EntityType.BODY),BodyType.SHEET),qBodyType(qEverything(EntityType.BODY),BodyType.WIRE)])});
    });
