/* @ds-bundle: {"format":3,"namespace":"NTopDesignSystem_a185b5","components":[],"sourceHashes":{"ui_kits/app/BlockLibrary.jsx":"06bfaf6250eb","ui_kits/app/Notebook.jsx":"3708a3aa5733","ui_kits/app/PropertiesPanel.jsx":"5f45c7504df8","ui_kits/app/Ribbon.jsx":"c0eed504dec3","ui_kits/app/StatusBar.jsx":"71c8ca644fa0","ui_kits/app/TitleBar.jsx":"f5b880848a82","ui_kits/app/Viewport.jsx":"96032154aabf","ui_kits/website/CTABand.jsx":"ed2e13c4fd22","ui_kits/website/CapabilityGrid.jsx":"a31582f2048c","ui_kits/website/CaseStudyCard.jsx":"416692defc57","ui_kits/website/Footer.jsx":"bc3853a70278","ui_kits/website/Hero.jsx":"41b49c9d0330","ui_kits/website/IndustriesRow.jsx":"d11cdcd68768","ui_kits/website/TestimonialBlock.jsx":"a3857b4c8641","ui_kits/website/TopNav.jsx":"606875ca1a8e"},"inlinedExternals":[],"unexposedExports":[]} */

(() => {

const __ds_ns = (window.NTopDesignSystem_a185b5 = window.NTopDesignSystem_a185b5 || {});

const __ds_scope = {};

(__ds_ns.__errors = __ds_ns.__errors || []);

// ui_kits/app/BlockLibrary.jsx
try { (() => {
function BlockLibrary() {
  const sections = [{
    h: 'Primitives',
    items: ['Box', 'Sphere', 'Cylinder', 'Torus', 'Cone']
  }, {
    h: 'Boolean',
    items: ['Union', 'Difference', 'Intersect', 'Smooth Union']
  }, {
    h: 'Lattice',
    items: ['Graph Lattice', 'Walled TPMS', 'Gyroid', 'Schwarz-P', 'Honeycomb']
  }, {
    h: 'Field',
    items: ['Thickness Field', 'Linear Ramp', 'Gradient', 'Remap Field']
  }, {
    h: 'Transform',
    items: ['Transform', 'Mirror', 'Pattern']
  }];
  return /*#__PURE__*/React.createElement("aside", {
    style: blStyles.wrap
  }, /*#__PURE__*/React.createElement("div", {
    style: blStyles.header
  }, /*#__PURE__*/React.createElement("div", {
    style: blStyles.title
  }, "Block Library"), /*#__PURE__*/React.createElement("div", {
    style: blStyles.search
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      color: '#5B636D'
    }
  }, "\u2315"), /*#__PURE__*/React.createElement("span", {
    style: blStyles.searchP
  }, "Search blocks\u2026"))), /*#__PURE__*/React.createElement("div", {
    style: blStyles.scroll
  }, sections.map(s => /*#__PURE__*/React.createElement("div", {
    key: s.h
  }, /*#__PURE__*/React.createElement("div", {
    style: blStyles.section
  }, s.h), s.items.map(i => /*#__PURE__*/React.createElement("div", {
    key: i,
    style: blStyles.item
  }, /*#__PURE__*/React.createElement("div", {
    style: blStyles.iconBox
  }), /*#__PURE__*/React.createElement("span", null, i)))))));
}
const blStyles = {
  wrap: {
    width: 240,
    background: '#171A1E',
    borderRight: '1px solid #23272D',
    display: 'flex',
    flexDirection: 'column',
    color: '#CBD0D6',
    fontFamily: 'Inter, sans-serif'
  },
  header: {
    padding: '12px 14px',
    borderBottom: '1px solid #23272D'
  },
  title: {
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 10,
    color: '#5B636D',
    letterSpacing: '0.12em',
    textTransform: 'uppercase',
    marginBottom: 10
  },
  search: {
    display: 'flex',
    alignItems: 'center',
    gap: 8,
    background: '#0E1013',
    border: '1px solid #23272D',
    borderRadius: 4,
    padding: '6px 10px'
  },
  searchP: {
    color: '#5B636D',
    fontSize: 12
  },
  scroll: {
    flex: 1,
    overflow: 'auto',
    padding: '8px 0'
  },
  section: {
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 10,
    color: '#5B636D',
    letterSpacing: '0.12em',
    textTransform: 'uppercase',
    padding: '12px 14px 6px'
  },
  item: {
    display: 'flex',
    alignItems: 'center',
    gap: 10,
    padding: '6px 14px',
    fontSize: 12,
    cursor: 'pointer'
  },
  iconBox: {
    width: 16,
    height: 16,
    background: '#2E333A',
    borderRadius: 3,
    border: '1px solid #3A404A'
  }
};
Object.assign(window, {
  BlockLibrary
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/app/BlockLibrary.jsx", error: String((e && e.message) || e) }); }

// ui_kits/app/Notebook.jsx
try { (() => {
function Notebook() {
  const blocks = [{
    id: 1,
    x: 20,
    y: 40,
    t: 'Import CAD',
    v: 'bracket_v2.step',
    active: false
  }, {
    id: 2,
    x: 260,
    y: 40,
    t: 'Extract Shell',
    v: 'offset: 0.5mm',
    active: false
  }, {
    id: 3,
    x: 20,
    y: 160,
    t: 'Graph Lattice',
    v: 'cell: 4mm',
    active: true
  }, {
    id: 4,
    x: 260,
    y: 160,
    t: 'Thickness Field',
    v: '0.4 → 1.2mm',
    active: false
  }, {
    id: 5,
    x: 500,
    y: 100,
    t: 'Boolean Union',
    v: 'shell + lattice',
    active: false
  }];
  return /*#__PURE__*/React.createElement("div", {
    style: nbStyles.wrap
  }, /*#__PURE__*/React.createElement("div", {
    style: nbStyles.toolbar
  }, /*#__PURE__*/React.createElement("span", {
    style: nbStyles.crumb
  }, "Notebook"), /*#__PURE__*/React.createElement("span", {
    style: nbStyles.crumbSep
  }, "/"), /*#__PURE__*/React.createElement("span", {
    style: nbStyles.crumbActive
  }, "main"), /*#__PURE__*/React.createElement("div", {
    style: {
      flex: 1
    }
  }), /*#__PURE__*/React.createElement("span", {
    style: nbStyles.state
  }, "\u25CF Computed")), /*#__PURE__*/React.createElement("div", {
    style: nbStyles.canvas
  }, /*#__PURE__*/React.createElement("svg", {
    style: nbStyles.wires
  }, /*#__PURE__*/React.createElement("path", {
    d: "M 150 70 C 220 70, 220 70, 260 70",
    stroke: "#FF7A1A",
    strokeWidth: "1.5",
    fill: "none"
  }), /*#__PURE__*/React.createElement("path", {
    d: "M 150 190 C 220 190, 220 190, 260 190",
    stroke: "#5B636D",
    strokeWidth: "1.5",
    fill: "none"
  }), /*#__PURE__*/React.createElement("path", {
    d: "M 390 70 C 450 70, 450 130, 500 130",
    stroke: "#5B636D",
    strokeWidth: "1.5",
    fill: "none"
  }), /*#__PURE__*/React.createElement("path", {
    d: "M 390 190 C 450 190, 450 130, 500 130",
    stroke: "#5B636D",
    strokeWidth: "1.5",
    fill: "none"
  })), blocks.map(b => /*#__PURE__*/React.createElement("div", {
    key: b.id,
    style: {
      ...nbStyles.block,
      left: b.x,
      top: b.y,
      borderColor: b.active ? '#FF7A1A' : '#2E333A',
      boxShadow: b.active ? '0 0 0 1px rgba(255,122,26,0.4), 0 6px 16px rgba(0,0,0,0.5)' : '0 2px 6px rgba(0,0,0,0.4)'
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: nbStyles.blockHead
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      ...nbStyles.dot,
      background: b.active ? '#FF7A1A' : '#5B636D'
    }
  }), b.t), /*#__PURE__*/React.createElement("div", {
    style: nbStyles.blockVal
  }, b.v), /*#__PURE__*/React.createElement("span", {
    style: {
      ...nbStyles.port,
      top: 18,
      left: -4
    }
  }), /*#__PURE__*/React.createElement("span", {
    style: {
      ...nbStyles.port,
      top: 18,
      right: -4
    }
  })))));
}
const nbStyles = {
  wrap: {
    flex: '0 0 640px',
    background: '#0E1013',
    borderRight: '1px solid #23272D',
    display: 'flex',
    flexDirection: 'column'
  },
  toolbar: {
    display: 'flex',
    alignItems: 'center',
    gap: 6,
    padding: '8px 14px',
    borderBottom: '1px solid #23272D',
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 11,
    color: '#A7AEB6'
  },
  crumb: {
    color: '#5B636D'
  },
  crumbSep: {
    color: '#3A404A'
  },
  crumbActive: {
    color: '#F2F4F6'
  },
  state: {
    color: '#4CD964',
    fontSize: 10
  },
  canvas: {
    flex: 1,
    position: 'relative',
    backgroundImage: 'radial-gradient(circle at 50% 50%, #2E333A 0 1px, transparent 1px)',
    backgroundSize: '20px 20px'
  },
  wires: {
    position: 'absolute',
    inset: 0,
    width: '100%',
    height: '100%',
    pointerEvents: 'none'
  },
  block: {
    position: 'absolute',
    width: 130,
    background: '#1C2024',
    border: '1px solid #2E333A',
    borderRadius: 6,
    padding: '10px 12px',
    color: '#F2F4F6',
    fontFamily: 'Inter, sans-serif'
  },
  blockHead: {
    fontSize: 11,
    fontWeight: 600,
    display: 'flex',
    alignItems: 'center',
    gap: 6
  },
  blockVal: {
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 10,
    color: '#A7AEB6',
    marginTop: 4
  },
  dot: {
    width: 6,
    height: 6,
    borderRadius: 999
  },
  port: {
    position: 'absolute',
    width: 8,
    height: 8,
    background: '#3A404A',
    borderRadius: 999,
    border: '1px solid #171A1E'
  }
};
Object.assign(window, {
  Notebook
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/app/Notebook.jsx", error: String((e && e.message) || e) }); }

// ui_kits/app/PropertiesPanel.jsx
try { (() => {
function PropertiesPanel() {
  const params = [['Cell type', 'Graph (BCC)'], ['Cell size', '4.00 mm'], ['Beam thickness', '0.40 mm'], ['Thickness field', 'linear_ramp_01'], ['Thickness min', '0.40 mm'], ['Thickness max', '1.20 mm'], ['Orientation', 'World X']];
  return /*#__PURE__*/React.createElement("aside", {
    style: ppStyles.wrap
  }, /*#__PURE__*/React.createElement("div", {
    style: ppStyles.tabs
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      ...ppStyles.tab,
      ...ppStyles.tabActive
    }
  }, "Properties"), /*#__PURE__*/React.createElement("div", {
    style: ppStyles.tab
  }, "Output"), /*#__PURE__*/React.createElement("div", {
    style: ppStyles.tab
  }, "Timeline")), /*#__PURE__*/React.createElement("div", {
    style: ppStyles.header
  }, /*#__PURE__*/React.createElement("div", {
    style: ppStyles.blockTitle
  }, /*#__PURE__*/React.createElement("span", {
    style: ppStyles.dot
  }), " Graph Lattice"), /*#__PURE__*/React.createElement("div", {
    style: ppStyles.blockId
  }, "block_id: 0x3A419B")), /*#__PURE__*/React.createElement("div", {
    style: ppStyles.section
  }, "Parameters"), /*#__PURE__*/React.createElement("div", {
    style: ppStyles.params
  }, params.map(([k, v]) => /*#__PURE__*/React.createElement("div", {
    key: k,
    style: ppStyles.row
  }, /*#__PURE__*/React.createElement("div", {
    style: ppStyles.k
  }, k), /*#__PURE__*/React.createElement("div", {
    style: ppStyles.v
  }, v)))), /*#__PURE__*/React.createElement("div", {
    style: ppStyles.footer
  }, /*#__PURE__*/React.createElement("button", {
    style: ppStyles.btn
  }, "Recompute"), /*#__PURE__*/React.createElement("button", {
    style: ppStyles.btnGhost
  }, "Preview")));
}
const ppStyles = {
  wrap: {
    width: 280,
    background: '#171A1E',
    borderLeft: '1px solid #23272D',
    color: '#F2F4F6',
    fontFamily: 'Inter, sans-serif',
    display: 'flex',
    flexDirection: 'column'
  },
  tabs: {
    display: 'flex',
    borderBottom: '1px solid #23272D'
  },
  tab: {
    flex: 1,
    padding: '10px 12px',
    fontSize: 11,
    color: '#A7AEB6',
    textAlign: 'center',
    cursor: 'pointer',
    borderBottom: '2px solid transparent'
  },
  tabActive: {
    color: '#F2F4F6',
    borderBottomColor: '#FF7A1A'
  },
  header: {
    padding: '14px 16px',
    borderBottom: '1px solid #23272D'
  },
  blockTitle: {
    fontSize: 14,
    fontWeight: 600,
    display: 'flex',
    alignItems: 'center',
    gap: 8
  },
  dot: {
    width: 8,
    height: 8,
    borderRadius: 999,
    background: '#FF7A1A',
    boxShadow: '0 0 8px rgba(255,122,26,0.6)'
  },
  blockId: {
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 10,
    color: '#5B636D',
    marginTop: 4
  },
  section: {
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 10,
    letterSpacing: '0.12em',
    textTransform: 'uppercase',
    color: '#5B636D',
    padding: '14px 16px 6px'
  },
  params: {
    padding: '0 16px',
    flex: 1
  },
  row: {
    display: 'flex',
    justifyContent: 'space-between',
    padding: '8px 0',
    borderBottom: '1px solid #23272D',
    fontSize: 12
  },
  k: {
    color: '#A7AEB6'
  },
  v: {
    fontFamily: 'JetBrains Mono, monospace',
    color: '#F2F4F6'
  },
  footer: {
    padding: 14,
    borderTop: '1px solid #23272D',
    display: 'flex',
    gap: 8
  },
  btn: {
    flex: 1,
    background: '#FF7A1A',
    color: '#0B0D0F',
    border: 'none',
    padding: '10px',
    borderRadius: 4,
    fontWeight: 600,
    fontSize: 12,
    cursor: 'pointer'
  },
  btnGhost: {
    flex: 1,
    background: 'transparent',
    color: '#CBD0D6',
    border: '1px solid #2E333A',
    padding: '10px',
    borderRadius: 4,
    fontSize: 12,
    cursor: 'pointer'
  }
};
Object.assign(window, {
  PropertiesPanel
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/app/PropertiesPanel.jsx", error: String((e && e.message) || e) }); }

// ui_kits/app/Ribbon.jsx
try { (() => {
function Ribbon() {
  const tabs = ['Home', 'Modeling', 'Simulation', 'Lattices', 'Exchange', 'View', 'Help'];
  const groups = [{
    label: 'Clipboard',
    items: ['Cut', 'Copy', 'Paste']
  }, {
    label: 'Geometry',
    items: ['Primitive', 'Sketch', 'Import', 'Implicit', 'Lattice', 'Field']
  }, {
    label: 'Boolean',
    items: ['Union', 'Difference', 'Intersect', 'Offset']
  }, {
    label: 'Transform',
    items: ['Move', 'Rotate', 'Mirror', 'Array']
  }, {
    label: 'Analyze',
    items: ['Measure', 'Inspect', 'Volume']
  }];
  return /*#__PURE__*/React.createElement("div", {
    style: rbStyles.wrap
  }, /*#__PURE__*/React.createElement("div", {
    style: rbStyles.tabs
  }, tabs.map((t, i) => /*#__PURE__*/React.createElement("div", {
    key: t,
    style: {
      ...rbStyles.tab,
      ...(i === 1 ? rbStyles.tabActive : {})
    }
  }, t))), /*#__PURE__*/React.createElement("div", {
    style: rbStyles.groups
  }, groups.map(g => /*#__PURE__*/React.createElement("div", {
    key: g.label,
    style: rbStyles.group
  }, /*#__PURE__*/React.createElement("div", {
    style: rbStyles.gItems
  }, g.items.map(it => /*#__PURE__*/React.createElement("div", {
    key: it,
    style: rbStyles.gItem
  }, /*#__PURE__*/React.createElement("div", {
    style: rbStyles.icon
  }), /*#__PURE__*/React.createElement("div", {
    style: rbStyles.iLabel
  }, it)))), /*#__PURE__*/React.createElement("div", {
    style: rbStyles.gLabel
  }, g.label)))));
}
const rbStyles = {
  wrap: {
    background: '#1C2024',
    borderBottom: '1px solid #23272D'
  },
  tabs: {
    display: 'flex',
    gap: 0,
    borderBottom: '1px solid #23272D',
    paddingLeft: 12
  },
  tab: {
    padding: '8px 16px',
    fontFamily: 'Inter, sans-serif',
    fontSize: 12,
    color: '#A7AEB6',
    cursor: 'pointer',
    borderBottom: '2px solid transparent'
  },
  tabActive: {
    color: '#F2F4F6',
    borderBottomColor: '#FF7A1A'
  },
  groups: {
    display: 'flex',
    gap: 0,
    height: 84
  },
  group: {
    borderRight: '1px solid #23272D',
    padding: '6px 12px 4px',
    display: 'flex',
    flexDirection: 'column',
    justifyContent: 'space-between'
  },
  gItems: {
    display: 'flex',
    gap: 4
  },
  gItem: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    padding: '2px 6px',
    borderRadius: 4,
    cursor: 'pointer',
    minWidth: 48
  },
  icon: {
    width: 22,
    height: 22,
    background: '#2E333A',
    borderRadius: 4,
    marginBottom: 4,
    border: '1px solid #3A404A'
  },
  iLabel: {
    fontSize: 10,
    color: '#CBD0D6',
    fontFamily: 'Inter, sans-serif'
  },
  gLabel: {
    fontSize: 10,
    color: '#5B636D',
    fontFamily: 'JetBrains Mono, monospace',
    textAlign: 'center',
    textTransform: 'uppercase',
    letterSpacing: '0.08em'
  }
};
Object.assign(window, {
  Ribbon
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/app/Ribbon.jsx", error: String((e && e.message) || e) }); }

// ui_kits/app/StatusBar.jsx
try { (() => {
function StatusBar() {
  return /*#__PURE__*/React.createElement("div", {
    style: sbStyles.wrap
  }, /*#__PURE__*/React.createElement("span", {
    style: sbStyles.item
  }, /*#__PURE__*/React.createElement("span", {
    style: sbStyles.ok
  }, "\u25CF"), " Computed in 2.41s"), /*#__PURE__*/React.createElement("span", {
    style: sbStyles.sep
  }), /*#__PURE__*/React.createElement("span", {
    style: sbStyles.item
  }, "18.42 cm\xB3 \xB7 2.42M tris"), /*#__PURE__*/React.createElement("div", {
    style: {
      flex: 1
    }
  }), /*#__PURE__*/React.createElement("span", {
    style: sbStyles.item
  }, "Units: mm"), /*#__PURE__*/React.createElement("span", {
    style: sbStyles.sep
  }), /*#__PURE__*/React.createElement("span", {
    style: sbStyles.item
  }, "GPU: RTX A5000"), /*#__PURE__*/React.createElement("span", {
    style: sbStyles.sep
  }), /*#__PURE__*/React.createElement("span", {
    style: sbStyles.item
  }, "nTop 5.2.3"));
}
const sbStyles = {
  wrap: {
    height: 24,
    background: '#0E1013',
    borderTop: '1px solid #23272D',
    display: 'flex',
    alignItems: 'center',
    padding: '0 14px',
    gap: 10,
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 10,
    color: '#A7AEB6'
  },
  item: {
    display: 'flex',
    alignItems: 'center',
    gap: 6
  },
  ok: {
    color: '#4CD964',
    fontSize: 8
  },
  sep: {
    width: 1,
    height: 12,
    background: '#23272D'
  }
};
Object.assign(window, {
  StatusBar
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/app/StatusBar.jsx", error: String((e && e.message) || e) }); }

// ui_kits/app/TitleBar.jsx
try { (() => {
function TitleBar() {
  return /*#__PURE__*/React.createElement("div", {
    style: tbStyles.wrap
  }, /*#__PURE__*/React.createElement("div", {
    style: tbStyles.left
  }, /*#__PURE__*/React.createElement("span", {
    style: tbStyles.logo
  }, "nTop"), /*#__PURE__*/React.createElement("span", {
    style: tbStyles.sep
  }), /*#__PURE__*/React.createElement("span", {
    style: tbStyles.file
  }, "bracket_lattice_v4.ntop"), /*#__PURE__*/React.createElement("span", {
    style: tbStyles.dot
  }, "\u25CF")), /*#__PURE__*/React.createElement("div", {
    style: tbStyles.tabs
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      ...tbStyles.tab,
      ...tbStyles.tabActive
    }
  }, "bracket_lattice_v4"), /*#__PURE__*/React.createElement("div", {
    style: tbStyles.tab
  }, "heat_exchanger"), /*#__PURE__*/React.createElement("div", {
    style: tbStyles.tab
  }, "+")), /*#__PURE__*/React.createElement("div", {
    style: tbStyles.right
  }, /*#__PURE__*/React.createElement("span", {
    style: tbStyles.user
  }, "JM")));
}
const tbStyles = {
  wrap: {
    height: 40,
    background: '#171A1E',
    display: 'flex',
    alignItems: 'center',
    borderBottom: '1px solid #23272D',
    color: '#CBD0D6',
    fontFamily: 'Inter, sans-serif',
    fontSize: 12
  },
  left: {
    display: 'flex',
    alignItems: 'center',
    gap: 12,
    padding: '0 14px'
  },
  logo: {
    fontFamily: 'Inter Tight, sans-serif',
    fontWeight: 700,
    color: '#FF7A1A',
    letterSpacing: '-0.02em',
    fontSize: 14
  },
  sep: {
    width: 1,
    height: 14,
    background: '#2E333A'
  },
  file: {
    color: '#F2F4F6',
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 11
  },
  dot: {
    color: '#FF7A1A',
    fontSize: 8
  },
  tabs: {
    display: 'flex',
    alignItems: 'center',
    gap: 4,
    marginLeft: 32,
    flex: 1
  },
  tab: {
    padding: '6px 14px',
    background: '#1C2024',
    borderRadius: '6px 6px 0 0',
    fontSize: 11,
    color: '#A7AEB6',
    cursor: 'pointer'
  },
  tabActive: {
    background: '#0E1013',
    color: '#F2F4F6',
    borderBottom: '2px solid #FF7A1A'
  },
  right: {
    padding: '0 14px'
  },
  user: {
    width: 24,
    height: 24,
    borderRadius: 999,
    background: '#FF7A1A',
    color: '#0B0D0F',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    fontSize: 10,
    fontWeight: 700
  }
};
Object.assign(window, {
  TitleBar
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/app/TitleBar.jsx", error: String((e && e.message) || e) }); }

// ui_kits/app/Viewport.jsx
try { (() => {
function Viewport() {
  return /*#__PURE__*/React.createElement("div", {
    style: vpStyles.wrap
  }, /*#__PURE__*/React.createElement("div", {
    style: vpStyles.toolbar
  }, /*#__PURE__*/React.createElement("span", {
    style: vpStyles.tool
  }, "Orbit"), /*#__PURE__*/React.createElement("span", {
    style: vpStyles.tool
  }, "Pan"), /*#__PURE__*/React.createElement("span", {
    style: vpStyles.tool
  }, "Fit"), /*#__PURE__*/React.createElement("div", {
    style: {
      flex: 1
    }
  }), /*#__PURE__*/React.createElement("span", {
    style: vpStyles.tool
  }, "Wire"), /*#__PURE__*/React.createElement("span", {
    style: {
      ...vpStyles.tool,
      color: '#FF7A1A'
    }
  }, "Shaded"), /*#__PURE__*/React.createElement("span", {
    style: vpStyles.tool
  }, "X-Ray")), /*#__PURE__*/React.createElement("div", {
    style: vpStyles.canvas
  }, /*#__PURE__*/React.createElement("div", {
    style: vpStyles.part
  }, /*#__PURE__*/React.createElement("div", {
    style: vpStyles.partInner
  }), /*#__PURE__*/React.createElement("div", {
    style: vpStyles.partLattice
  })), /*#__PURE__*/React.createElement("div", {
    style: vpStyles.floor
  }), /*#__PURE__*/React.createElement("div", {
    style: vpStyles.gizmo
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      ...vpStyles.axis,
      background: '#FF7A1A'
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: vpStyles.axisLbl
  }, "X")), /*#__PURE__*/React.createElement("div", {
    style: {
      ...vpStyles.axis,
      background: '#4CD964',
      transform: 'rotate(-90deg)',
      top: 14,
      left: 14
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: vpStyles.axisLbl
  }, "Y")), /*#__PURE__*/React.createElement("div", {
    style: {
      position: 'absolute',
      top: 24,
      left: 24,
      width: 8,
      height: 8,
      borderRadius: 999,
      background: '#2FA7FF',
      border: '1px solid #171A1E'
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      ...vpStyles.axisLbl,
      position: 'absolute',
      top: -18,
      left: -2,
      color: '#2FA7FF'
    }
  }, "Z"))), /*#__PURE__*/React.createElement("div", {
    style: vpStyles.stats
  }, /*#__PURE__*/React.createElement("div", null, /*#__PURE__*/React.createElement("span", {
    style: vpStyles.lbl
  }, "Tris"), " 2,419,882"), /*#__PURE__*/React.createElement("div", null, /*#__PURE__*/React.createElement("span", {
    style: vpStyles.lbl
  }, "Volume"), " 18.42 cm\xB3"), /*#__PURE__*/React.createElement("div", null, /*#__PURE__*/React.createElement("span", {
    style: vpStyles.lbl
  }, "Mass"), " 48.6 g (Ti-6Al-4V)"))));
}
const vpStyles = {
  wrap: {
    flex: 1,
    display: 'flex',
    flexDirection: 'column',
    background: '#0B0D0F'
  },
  toolbar: {
    display: 'flex',
    gap: 12,
    padding: '8px 14px',
    borderBottom: '1px solid #23272D',
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 11,
    color: '#A7AEB6'
  },
  tool: {
    cursor: 'pointer'
  },
  canvas: {
    flex: 1,
    position: 'relative',
    background: 'radial-gradient(ellipse at 50% 40%, #1A1D22 0%, #0B0D0F 70%)',
    overflow: 'hidden'
  },
  part: {
    position: 'absolute',
    top: '30%',
    left: '50%',
    transform: 'translateX(-50%) rotateX(20deg) rotateZ(-15deg)',
    width: 320,
    height: 220,
    transformStyle: 'preserve-3d'
  },
  partInner: {
    position: 'absolute',
    inset: 0,
    background: 'linear-gradient(135deg, #3A404A, #1C2024)',
    borderRadius: '30% 8% 20% 8% / 20% 30% 8% 20%',
    boxShadow: 'inset 0 0 40px rgba(0,0,0,0.6), 0 10px 40px rgba(0,0,0,0.5)'
  },
  partLattice: {
    position: 'absolute',
    inset: 24,
    backgroundImage: 'radial-gradient(circle at 50% 50%, rgba(255,122,26,0.4) 0 1.5px, transparent 2px)',
    backgroundSize: '14px 14px',
    borderRadius: '30% 8% 20% 8% / 20% 30% 8% 20%',
    mixBlendMode: 'screen'
  },
  floor: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    height: 160,
    backgroundImage: 'linear-gradient(#2E333A 1px, transparent 1px), linear-gradient(90deg, #2E333A 1px, transparent 1px)',
    backgroundSize: '40px 40px',
    opacity: 0.15,
    transform: 'perspective(600px) rotateX(60deg)',
    transformOrigin: 'bottom'
  },
  gizmo: {
    position: 'absolute',
    bottom: 18,
    left: 18,
    width: 56,
    height: 56,
    borderRadius: 4
  },
  axis: {
    position: 'absolute',
    top: 28,
    left: 28,
    width: 20,
    height: 2,
    transformOrigin: 'left',
    borderRadius: 1
  },
  axisLbl: {
    position: 'absolute',
    right: -14,
    top: -6,
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 9,
    color: '#FF7A1A'
  },
  stats: {
    position: 'absolute',
    top: 14,
    right: 14,
    background: 'rgba(14,16,19,0.7)',
    border: '1px solid #23272D',
    borderRadius: 4,
    padding: '8px 12px',
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 11,
    color: '#CBD0D6',
    lineHeight: 1.6
  },
  lbl: {
    color: '#5B636D',
    marginRight: 4
  }
};
Object.assign(window, {
  Viewport
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/app/Viewport.jsx", error: String((e && e.message) || e) }); }

// ui_kits/website/CTABand.jsx
try { (() => {
function CTABand() {
  return /*#__PURE__*/React.createElement("section", {
    style: {
      background: '#0B0D0F',
      padding: '96px 28px',
      position: 'relative',
      overflow: 'hidden',
      borderTop: '1px solid rgba(255,255,255,0.05)'
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      position: 'absolute',
      inset: 0,
      backgroundImage: 'radial-gradient(circle at 50% 50%, rgba(255,122,26,0.1) 0 1px, transparent 2px)',
      backgroundSize: '22px 22px',
      opacity: 0.5
    }
  }), /*#__PURE__*/React.createElement("div", {
    style: {
      maxWidth: 900,
      margin: '0 auto',
      textAlign: 'center',
      position: 'relative'
    }
  }, /*#__PURE__*/React.createElement("h2", {
    style: {
      fontFamily: 'Inter Tight, sans-serif',
      fontSize: 'clamp(36px, 5vw, 56px)',
      fontWeight: 600,
      letterSpacing: '-0.02em',
      color: '#F2F4F6',
      margin: 0,
      textWrap: 'balance'
    }
  }, "See what's possible."), /*#__PURE__*/React.createElement("p", {
    style: {
      fontSize: 18,
      color: '#CBD0D6',
      marginTop: 12,
      maxWidth: 560,
      marginLeft: 'auto',
      marginRight: 'auto'
    }
  }, "Talk directly with an engineer. No sales pitch."), /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      gap: 14,
      justifyContent: 'center',
      marginTop: 32
    }
  }, /*#__PURE__*/React.createElement("a", {
    style: {
      background: '#FF7A1A',
      color: '#0B0D0F',
      padding: '14px 22px',
      borderRadius: 8,
      fontWeight: 600,
      cursor: 'pointer',
      boxShadow: '0 0 0 1px rgba(255,122,26,0.4), 0 0 24px rgba(255,122,26,0.18)'
    }
  }, "Talk to an engineer"), /*#__PURE__*/React.createElement("a", {
    style: {
      color: '#F2F4F6',
      padding: '14px 22px',
      border: '1px solid rgba(255,255,255,0.14)',
      borderRadius: 8,
      cursor: 'pointer',
      fontWeight: 500
    }
  }, "Interactive demo"))));
}
Object.assign(window, {
  CTABand
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/website/CTABand.jsx", error: String((e && e.message) || e) }); }

// ui_kits/website/CapabilityGrid.jsx
try { (() => {
function CapabilityGrid() {
  const items = [{
    k: 'Modeling',
    t: 'Implicit geometry that never breaks.',
    d: 'Iterate on models in real-time with a responsive, reliable implicit toolset.'
  }, {
    k: 'Simulation',
    t: 'Physics in the loop, not as an afterthought.',
    d: 'Evaluate dozens of variants simultaneously with embedded FEA and CFD.'
  }, {
    k: 'Physics AI',
    t: 'Optimization without the guesswork.',
    d: 'Reach better outcomes in a fraction of the time on multidisciplinary problems.'
  }, {
    k: 'Automation',
    t: 'Processes, not just parts.',
    d: 'Integrate nTop with your existing design, simulation, and production stack.'
  }];
  return /*#__PURE__*/React.createElement("section", {
    style: capStyles.wrap
  }, /*#__PURE__*/React.createElement("div", {
    style: capStyles.inner
  }, /*#__PURE__*/React.createElement("div", {
    style: capStyles.eyebrow
  }, "Platform"), /*#__PURE__*/React.createElement("span", {
    style: capStyles.rule
  }), /*#__PURE__*/React.createElement("h2", {
    style: capStyles.h2
  }, "One platform, end-to-end."), /*#__PURE__*/React.createElement("div", {
    style: capStyles.grid
  }, items.map(it => /*#__PURE__*/React.createElement("div", {
    style: capStyles.card,
    key: it.k
  }, /*#__PURE__*/React.createElement("div", {
    style: capStyles.k
  }, it.k), /*#__PURE__*/React.createElement("div", {
    style: capStyles.t
  }, it.t), /*#__PURE__*/React.createElement("div", {
    style: capStyles.d
  }, it.d), /*#__PURE__*/React.createElement("div", {
    style: capStyles.link
  }, "Capabilities \u2192"))))));
}
const capStyles = {
  wrap: {
    background: '#F5F6F7',
    padding: '128px 0'
  },
  inner: {
    maxWidth: 1280,
    margin: '0 auto',
    padding: '0 28px'
  },
  eyebrow: {
    fontSize: 12,
    textTransform: 'uppercase',
    letterSpacing: '0.12em',
    fontWeight: 600,
    color: '#FF7A1A'
  },
  rule: {
    display: 'inline-block',
    width: 48,
    height: 2,
    background: '#FF7A1A',
    marginTop: 12,
    marginBottom: 16
  },
  h2: {
    fontFamily: 'Inter Tight, sans-serif',
    fontSize: 44,
    fontWeight: 600,
    letterSpacing: '-0.02em',
    color: '#0B0D0F',
    margin: '0 0 48px',
    maxWidth: 640
  },
  grid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(4, 1fr)',
    gap: 16
  },
  card: {
    background: '#fff',
    border: '1px solid #E6E8EB',
    borderRadius: 12,
    padding: 24,
    boxShadow: '0 1px 2px rgba(11,13,15,0.04)'
  },
  k: {
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 11,
    color: '#FF7A1A',
    letterSpacing: '0.12em',
    textTransform: 'uppercase',
    fontWeight: 600
  },
  t: {
    fontFamily: 'Inter Tight, sans-serif',
    fontSize: 22,
    fontWeight: 600,
    color: '#0B0D0F',
    letterSpacing: '-0.01em',
    margin: '10px 0 8px',
    textWrap: 'balance'
  },
  d: {
    fontFamily: 'Inter, sans-serif',
    fontSize: 15,
    color: '#3E444C',
    lineHeight: 1.5,
    marginBottom: 20
  },
  link: {
    fontFamily: 'Inter, sans-serif',
    fontSize: 14,
    color: '#CC5800',
    fontWeight: 600,
    cursor: 'pointer'
  }
};
Object.assign(window, {
  CapabilityGrid
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/website/CapabilityGrid.jsx", error: String((e && e.message) || e) }); }

// ui_kits/website/CaseStudyCard.jsx
try { (() => {
function CaseStudyCard({
  tag = 'Aerospace',
  title = '50% lighter, 20% stiffer CubeSat assembly.',
  body = '[Customer name] used implicit lattices to reduce mass and part count while improving stiffness.',
  stats = [['50%', 'Mass reduced'], ['20%', 'Stiffer'], ['80%', 'Fewer parts']]
}) {
  return /*#__PURE__*/React.createElement("div", {
    style: csStyles.card
  }, /*#__PURE__*/React.createElement("div", {
    style: csStyles.image
  }, /*#__PURE__*/React.createElement("div", {
    style: csStyles.imageInner
  })), /*#__PURE__*/React.createElement("div", {
    style: csStyles.body
  }, /*#__PURE__*/React.createElement("div", {
    style: csStyles.tag
  }, tag), /*#__PURE__*/React.createElement("div", {
    style: csStyles.title
  }, title), /*#__PURE__*/React.createElement("div", {
    style: csStyles.p
  }, body), /*#__PURE__*/React.createElement("div", {
    style: csStyles.stats
  }, stats.map(([n, l]) => /*#__PURE__*/React.createElement("div", {
    key: l,
    style: csStyles.stat
  }, /*#__PURE__*/React.createElement("div", {
    style: csStyles.n
  }, n), /*#__PURE__*/React.createElement("div", {
    style: csStyles.l
  }, l.toUpperCase()))))));
}
const csStyles = {
  card: {
    background: '#fff',
    border: '1px solid #E6E8EB',
    borderRadius: 12,
    overflow: 'hidden',
    boxShadow: '0 4px 12px rgba(11,13,15,0.06)'
  },
  image: {
    aspectRatio: '16/9',
    background: 'radial-gradient(60% 60% at 50% 50%, #2A1A0E, #0B0D0F)',
    position: 'relative'
  },
  imageInner: {
    position: 'absolute',
    inset: 0,
    backgroundImage: 'radial-gradient(circle at 50% 50%, rgba(255,122,26,0.18) 0 1.5px, transparent 2px)',
    backgroundSize: '16px 16px'
  },
  body: {
    padding: 24
  },
  tag: {
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 11,
    textTransform: 'uppercase',
    letterSpacing: '0.12em',
    color: '#FF7A1A',
    fontWeight: 600
  },
  title: {
    fontFamily: 'Inter Tight, sans-serif',
    fontSize: 22,
    fontWeight: 600,
    letterSpacing: '-0.01em',
    color: '#0B0D0F',
    margin: '8px 0 6px',
    textWrap: 'balance'
  },
  p: {
    fontSize: 14,
    color: '#3E444C',
    lineHeight: 1.55
  },
  stats: {
    display: 'flex',
    gap: 24,
    marginTop: 16,
    paddingTop: 16,
    borderTop: '1px solid #E6E8EB'
  },
  stat: {},
  n: {
    fontFamily: 'Inter Tight, sans-serif',
    fontSize: 22,
    fontWeight: 600,
    color: '#0B0D0F',
    letterSpacing: '-0.02em'
  },
  l: {
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 10,
    color: '#5B636D',
    letterSpacing: '0.08em',
    marginTop: 2
  }
};
Object.assign(window, {
  CaseStudyCard
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/website/CaseStudyCard.jsx", error: String((e && e.message) || e) }); }

// ui_kits/website/Footer.jsx
try { (() => {
function Footer() {
  const cols = [['Platform', ['Modeling', 'Simulation', 'Physics AI', 'Automation', 'Implicit Interop']], ['Applications', ['Lightweighting', 'Thermal', 'Lattices', 'Tooling', 'Design Automation']], ['Industries', ['Aerospace', 'Automotive', 'Medical', 'Consumer']], ['Company', ['About', 'Careers', 'Blog', 'Events', 'Contact']]];
  return /*#__PURE__*/React.createElement("footer", {
    style: {
      background: '#0B0D0F',
      padding: '80px 28px 32px',
      color: '#A7AEB6',
      borderTop: '1px solid rgba(255,255,255,0.05)'
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      maxWidth: 1280,
      margin: '0 auto',
      display: 'grid',
      gridTemplateColumns: '1.6fr repeat(4, 1fr)',
      gap: 48
    }
  }, /*#__PURE__*/React.createElement("div", null, /*#__PURE__*/React.createElement("div", {
    style: {
      color: '#F2F4F6',
      fontFamily: 'Inter Tight, sans-serif',
      fontWeight: 700,
      fontSize: 24,
      letterSpacing: '-0.02em'
    }
  }, "nTop"), /*#__PURE__*/React.createElement("div", {
    style: {
      marginTop: 12,
      fontSize: 13,
      lineHeight: 1.5,
      maxWidth: 260
    }
  }, "Computational design software for engineering teams developing high-performance products."), /*#__PURE__*/React.createElement("div", {
    style: {
      marginTop: 24,
      fontFamily: 'JetBrains Mono, monospace',
      fontSize: 11,
      color: '#5B636D'
    }
  }, "199 Lafayette St \xB7 New York, NY")), cols.map(([h, items]) => /*#__PURE__*/React.createElement("div", {
    key: h
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      color: '#F2F4F6',
      fontFamily: 'JetBrains Mono, monospace',
      fontSize: 11,
      letterSpacing: '0.12em',
      textTransform: 'uppercase',
      marginBottom: 16
    }
  }, h), items.map(i => /*#__PURE__*/React.createElement("div", {
    key: i,
    style: {
      fontSize: 14,
      padding: '6px 0',
      cursor: 'pointer'
    }
  }, i))))), /*#__PURE__*/React.createElement("div", {
    style: {
      maxWidth: 1280,
      margin: '48px auto 0',
      paddingTop: 24,
      borderTop: '1px solid rgba(255,255,255,0.08)',
      display: 'flex',
      justifyContent: 'space-between',
      fontFamily: 'JetBrains Mono, monospace',
      fontSize: 11,
      color: '#5B636D'
    }
  }, /*#__PURE__*/React.createElement("span", null, "\xA9 2026 nTop \u2014 formerly nTopology"), /*#__PURE__*/React.createElement("span", null, "Privacy \xB7 Terms \xB7 Cookies")));
}
Object.assign(window, {
  Footer
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/website/Footer.jsx", error: String((e && e.message) || e) }); }

// ui_kits/website/Hero.jsx
try { (() => {
function Hero() {
  return /*#__PURE__*/React.createElement("section", {
    style: heroStyles.wrap
  }, /*#__PURE__*/React.createElement("div", {
    style: heroStyles.lattice
  }), /*#__PURE__*/React.createElement("div", {
    style: heroStyles.glow
  }), /*#__PURE__*/React.createElement("div", {
    style: heroStyles.protect
  }), /*#__PURE__*/React.createElement("div", {
    style: heroStyles.inner
  }, /*#__PURE__*/React.createElement("div", {
    style: heroStyles.eyebrow
  }, "Computational Design Software"), /*#__PURE__*/React.createElement("h1", {
    style: heroStyles.h1
  }, "Design ", /*#__PURE__*/React.createElement("span", {
    style: {
      color: '#FF7A1A'
    }
  }, "without"), " rebuilds."), /*#__PURE__*/React.createElement("p", {
    style: heroStyles.lead
  }, "Unbreakable parametric models let you explore hundreds of design variants systematically \u2014 with manufacturing constraints, performance requirements, and analysis built in."), /*#__PURE__*/React.createElement("div", {
    style: heroStyles.ctas
  }, /*#__PURE__*/React.createElement("a", {
    style: heroStyles.primary
  }, "Interactive demo"), /*#__PURE__*/React.createElement("a", {
    style: heroStyles.ghost
  }, "Talk to an engineer \u2192")), /*#__PURE__*/React.createElement("span", {
    style: heroStyles.cap
  }, "* Actual product footage")));
}
const heroStyles = {
  wrap: {
    position: 'relative',
    background: '#0B0D0F',
    overflow: 'hidden',
    borderBottom: '1px solid rgba(255,255,255,0.05)'
  },
  lattice: {
    position: 'absolute',
    inset: 0,
    backgroundImage: 'radial-gradient(circle at 50% 50%, rgba(255,122,26,0.08) 0 1px, transparent 2px)',
    backgroundSize: '24px 24px',
    opacity: 0.45
  },
  glow: {
    position: 'absolute',
    top: '-20%',
    right: '-10%',
    width: '70%',
    height: '140%',
    background: 'radial-gradient(circle, rgba(255,122,26,0.18), transparent 60%)',
    filter: 'blur(40px)'
  },
  protect: {
    position: 'absolute',
    inset: 0,
    background: 'linear-gradient(to bottom, rgba(11,13,15,0.2), rgba(11,13,15,0.85))'
  },
  inner: {
    position: 'relative',
    maxWidth: 1280,
    margin: '0 auto',
    padding: '128px 28px 96px',
    zIndex: 2
  },
  eyebrow: {
    fontSize: 12,
    textTransform: 'uppercase',
    letterSpacing: '0.12em',
    fontWeight: 600,
    color: '#FF7A1A',
    marginBottom: 20
  },
  h1: {
    fontFamily: 'Inter Tight, sans-serif',
    fontWeight: 600,
    fontSize: 'clamp(56px, 8vw, 96px)',
    lineHeight: 1.02,
    letterSpacing: '-0.03em',
    color: '#F2F4F6',
    margin: 0,
    textWrap: 'balance',
    maxWidth: 900
  },
  lead: {
    fontFamily: 'Inter, sans-serif',
    fontSize: 20,
    lineHeight: 1.5,
    color: '#CBD0D6',
    marginTop: 24,
    maxWidth: 620,
    textWrap: 'pretty'
  },
  ctas: {
    display: 'flex',
    gap: 16,
    marginTop: 40,
    alignItems: 'center'
  },
  primary: {
    background: '#FF7A1A',
    color: '#0B0D0F',
    padding: '14px 22px',
    borderRadius: 8,
    fontWeight: 600,
    cursor: 'pointer',
    boxShadow: '0 0 0 1px rgba(255,122,26,0.4), 0 0 24px rgba(255,122,26,0.18)'
  },
  ghost: {
    color: '#F2F4F6',
    padding: '14px 0',
    cursor: 'pointer'
  },
  cap: {
    position: 'absolute',
    bottom: 20,
    right: 28,
    fontFamily: 'JetBrains Mono, monospace',
    fontSize: 11,
    color: '#A7AEB6'
  }
};
Object.assign(window, {
  Hero
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/website/Hero.jsx", error: String((e && e.message) || e) }); }

// ui_kits/website/IndustriesRow.jsx
try { (() => {
function IndustriesRow() {
  const items = ['Aerospace & Defense', 'Automotive', 'Medical', 'Consumer', 'Industrial'];
  return /*#__PURE__*/React.createElement("section", {
    style: {
      background: '#0B0D0F',
      padding: '96px 0',
      borderTop: '1px solid rgba(255,255,255,0.05)'
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      maxWidth: 1280,
      margin: '0 auto',
      padding: '0 28px'
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      fontSize: 12,
      textTransform: 'uppercase',
      letterSpacing: '0.12em',
      fontWeight: 600,
      color: '#FF7A1A'
    }
  }, "Industries"), /*#__PURE__*/React.createElement("h2", {
    style: {
      fontFamily: 'Inter Tight, sans-serif',
      fontSize: 44,
      fontWeight: 600,
      letterSpacing: '-0.02em',
      color: '#F2F4F6',
      margin: '16px 0 40px',
      maxWidth: 640
    }
  }, "For teams building mission-critical parts."), /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'grid',
      gridTemplateColumns: 'repeat(5, 1fr)',
      gap: 0,
      borderTop: '1px solid rgba(255,255,255,0.08)'
    }
  }, items.map(i => /*#__PURE__*/React.createElement("a", {
    key: i,
    style: {
      padding: '24px 0',
      color: '#CBD0D6',
      fontFamily: 'Inter, sans-serif',
      fontSize: 15,
      borderBottom: '1px solid rgba(255,255,255,0.08)',
      borderRight: '1px solid rgba(255,255,255,0.08)',
      cursor: 'pointer',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      paddingRight: 16,
      paddingLeft: 16
    }
  }, /*#__PURE__*/React.createElement("span", null, i), /*#__PURE__*/React.createElement("span", {
    style: {
      color: '#FF7A1A'
    }
  }, "\u2192"))))));
}
Object.assign(window, {
  IndustriesRow
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/website/IndustriesRow.jsx", error: String((e && e.message) || e) }); }

// ui_kits/website/TestimonialBlock.jsx
try { (() => {
function TestimonialBlock() {
  return /*#__PURE__*/React.createElement("section", {
    style: {
      background: '#F5F6F7',
      padding: '128px 0'
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      maxWidth: 900,
      margin: '0 auto',
      padding: '0 28px',
      textAlign: 'left'
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      color: '#FF7A1A',
      fontFamily: 'Inter Tight, sans-serif',
      fontSize: 80,
      lineHeight: 1,
      fontWeight: 700,
      letterSpacing: '-0.04em',
      marginBottom: 16
    }
  }, "\u201C"), /*#__PURE__*/React.createElement("blockquote", {
    style: {
      fontFamily: 'Inter Tight, sans-serif',
      fontSize: 36,
      lineHeight: 1.2,
      fontWeight: 500,
      letterSpacing: '-0.02em',
      color: '#0B0D0F',
      margin: 0,
      textWrap: 'balance'
    }
  }, "When we started using nTop, it was like all of a sudden we'd strapped a rocket engine to our backs. The speed with which you can create and iterate is game-changing."), /*#__PURE__*/React.createElement("div", {
    style: {
      marginTop: 32,
      display: 'flex',
      alignItems: 'center',
      gap: 12
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      width: 40,
      height: 40,
      borderRadius: 999,
      background: '#CBD0D6'
    }
  }), /*#__PURE__*/React.createElement("div", null, /*#__PURE__*/React.createElement("div", {
    style: {
      fontFamily: 'Inter, sans-serif',
      fontSize: 14,
      fontWeight: 600,
      color: '#0B0D0F'
    }
  }, "Director of Advanced Engineering"), /*#__PURE__*/React.createElement("div", {
    style: {
      fontFamily: 'JetBrains Mono, monospace',
      fontSize: 12,
      color: '#5B636D'
    }
  }, "Fortune 100 Automotive")))));
}
Object.assign(window, {
  TestimonialBlock
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/website/TestimonialBlock.jsx", error: String((e && e.message) || e) }); }

// ui_kits/website/TopNav.jsx
try { (() => {
function TopNav() {
  return /*#__PURE__*/React.createElement("header", {
    style: navStyles.wrap
  }, /*#__PURE__*/React.createElement("div", {
    style: navStyles.inner
  }, /*#__PURE__*/React.createElement("span", {
    style: navStyles.logo
  }, "nTop"), /*#__PURE__*/React.createElement("nav", {
    style: navStyles.nav
  }, /*#__PURE__*/React.createElement("a", {
    style: {
      ...navStyles.link,
      color: '#FF7A1A'
    }
  }, "Platform"), /*#__PURE__*/React.createElement("a", {
    style: navStyles.link
  }, "Applications"), /*#__PURE__*/React.createElement("a", {
    style: navStyles.link
  }, "Industries"), /*#__PURE__*/React.createElement("a", {
    style: navStyles.link
  }, "Resources"), /*#__PURE__*/React.createElement("a", {
    style: navStyles.link
  }, "Company")), /*#__PURE__*/React.createElement("div", {
    style: {
      flex: 1
    }
  }), /*#__PURE__*/React.createElement("a", {
    style: navStyles.secondary
  }, "Sign in"), /*#__PURE__*/React.createElement("a", {
    style: navStyles.primary
  }, "Talk to an engineer")));
}
const navStyles = {
  wrap: {
    position: 'sticky',
    top: 0,
    zIndex: 50,
    background: 'rgba(11,13,15,0.72)',
    backdropFilter: 'blur(12px) saturate(140%)',
    borderBottom: '1px solid rgba(255,255,255,0.08)'
  },
  inner: {
    maxWidth: 1280,
    margin: '0 auto',
    padding: '14px 28px',
    display: 'flex',
    alignItems: 'center',
    gap: 28
  },
  logo: {
    color: '#F2F4F6',
    fontFamily: 'Inter Tight, sans-serif',
    fontWeight: 700,
    fontSize: 20,
    letterSpacing: '-0.02em'
  },
  nav: {
    display: 'flex',
    gap: 24
  },
  link: {
    color: '#CBD0D6',
    fontSize: 14,
    textDecoration: 'none',
    cursor: 'pointer'
  },
  secondary: {
    color: '#CBD0D6',
    fontSize: 14,
    cursor: 'pointer'
  },
  primary: {
    background: '#FF7A1A',
    color: '#0B0D0F',
    padding: '9px 14px',
    borderRadius: 8,
    fontSize: 13,
    fontWeight: 600,
    cursor: 'pointer'
  }
};
Object.assign(window, {
  TopNav
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/website/TopNav.jsx", error: String((e && e.message) || e) }); }

})();
