{#
Template for the custom block analysis report.
Syntax is Jinja. This header comment is stripped on render.

Data the report needs:
  notebook_name        str    notebook file name without extension
  date                 str    ISO date of the analysis
  source_file          str    what was analyzed (the .ntop path)
  method               str    one-line description of how the data was gathered
  author               str
  title, description   str    notebook title and description (from the recipe; the API can't read them)
  summary              list   (label, count) rows for the summary table
  duplicate_names      list   (display name, definition count) for names shared by several custom blocks
  unresolved           list   "<buffer>: <block id>" for blocks whose function id wasn't found
  sections             list   {name, top_level, total}, in notebook order
  main_cbs             list   custom blocks instantiated in the main workflow:
                              {display_name, id, instances}
  defined_cb_count     int    custom blocks defined in the notebook
  tree                 str    pre-rendered dependency tree (box-drawing text)
  native_blocks        list   {name, instances}, sorted by instances desc, then name
#}

# {{ notebook_name }} — Custom Block Analysis

**Date:** {{ date }}
**File analyzed:** `{{ source_file }}`
**Method:** {{ method }}
**Author:** {{ author }}

---

## Description

{% if title %}
**{{ title }}**

{% endif %}
{% if description %}
{% for line in description.splitlines() %}
> {{ line | replace('#', '\\#') }}
{% endfor %}
{% else %}
*No notebook description.*
{% endif %}

---

## Summary

| | Count |
| :---- | :---- |
{% for label, n in summary %}
| {{ label }} | {{ n }} |
{% endfor %}

Total blocks is top-level blocks plus every block nested inside them, including a block wrapped by a variable. List containers and blocks inside custom block definitions aren't counted.

---

## Sections

| Section | Top-level blocks | Total blocks |
| :---- | :---- | :---- |
{% for s in sections %}
| {{ s.name }} | {{ s.top_level }} | {{ s.total }} |
{% endfor %}

Total is top-level blocks plus every block nested inside them, including a block wrapped by a variable.

---

## Custom Blocks Used in Main Workflow

{{ main_cbs | length }} unique custom blocks are directly instantiated in the main workflow out of {{ defined_cb_count }} defined in the notebook.

| # | Display Name | Custom Block | Instances in Main |
| :---- | :---- | :---- | :---- |
{% for cb in main_cbs %}
| {{ loop.index }} | {{ cb.display_name }} | `{{ cb.id }}` | {{ cb.instances }} |
{% endfor %}

---

## Custom Block Dependency Tree

Shows which custom blocks are nested inside other custom blocks. `[×N]` = number of direct instances in the main workflow.

```
{{ tree }}
```

{# Tree rules: top level is main_cbs sorted by display name, each with its [×N].
   Nested custom blocks are listed beneath their parent, recursively, without counts.
   Repeat a subtree in full wherever it appears. #}

---

## Native Blocks Used in Main Workflow

| Block | Instances |
| :---- | :---- |
{% for b in native_blocks %}
| `{{ b.name }}` | {{ b.instances }} |
{% endfor %}

{% if duplicate_names or unresolved %}

---

## Caveats

{% if duplicate_names %}
**Custom blocks sharing a display name.** `open_custom_block()` only takes a name, so where several definitions share one, their contents may have been read from the same definition. Treat the dependency tree and native block counts under these as unreliable:
{% for n, c in duplicate_names %}
- {{ n }} ({{ c }} definitions)
{% endfor %}

{% endif %}
{% if unresolved %}
**Blocks with no function id found ({{ unresolved | length }}),** not counted above:
{% for u in unresolved %}
- {{ u }}
{% endfor %}
{% endif %}
{% endif %}
