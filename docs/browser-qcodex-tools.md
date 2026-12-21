# Browser QCodex app tools

The signed ARM64 guest on viewer `e0108600` sent **28 app functions** in four namespaces. The full browser source review has **274** in twelve namespaces, including those 28. Thirteen `mcp__codex_tui` functions and the CLI’s built-in tools are counted separately. The signed sessions established the declarations. Each task needs its own execution and result check in the [workflow summary](browser-qcodex.md).

## Read a tool name

For example, `mcp__wordcraft__save_document` has namespace `mcp__wordcraft` and function `save_document`. The same short name can have different meanings in different apps. `mcp__files__open_document` opens a file through Files. `mcp__wordcraft__open_document` belongs to the linked WordCraft editor. Keep both fields when matching calls and results. See [the naming standard](mcp-tools.md).

The [signed service](https://github.com/CC-David-CC/webos-qcodex/blob/de18716d6ec49d66dcc00c91184d7ac40e89d58c1914970efd3f06015f979597/server/__init__.py) lists the allowed functions. Six sets of names and catalog digests were checked against the corresponding generated catalogs. All 28 names in the first four rows matched actual signed model requests. The viewer selected only `wordcraft` as an editor. A release can have fewer functions if a catalog fails validation, an app is missing or the profile disables it.

| Component guide | Namespace | In review | Offered on `e0108600` |
| --- | --- | ---: | ---: |
| [WordCraft](https://github.com/CC-David-CC/wordcraft/blob/faf29c1b4c1f91dc82b063f81518507b9f0e84d9/docs/browser-qcodex-179.md) | `mcp__wordcraft` | 20 | 20 |
| [Desktop](https://github.com/CC-David-CC/desktop/blob/4c0513fc2aa65f7a539b4323a76184e9da2ff8f4/docs/browser-qcodex-179.md) | `mcp__desktop` | 5 | 5 |
| [Files](https://github.com/CC-David-CC/files/blob/c173c51e1d0ee371d1e14e4e25d7326a268b3674/docs/browser-qcodex-179.md) | `mcp__files` | 2 | 2 |
| [Weather](https://github.com/CC-David-CC/pohoda/blob/9bfed0f1cabb172b922a9c6a0a4d156d658f4b28/docs/browser-qcodex-179.md) | `mcp__weather` | 1 | 1 |
| [GridCraft](https://github.com/CC-David-CC/gridcraft/blob/2a519b136ed08477e452ad5d5131e90e3608cef1/docs/browser-qcodex-179.md) | `mcp__gridcraft` | 23 | 0 |
| [DeckCraft](https://github.com/CC-David-CC/deckcraft/blob/eee4da36a43671b9b7474cde9037d079dcc43f97/docs/browser-qcodex-179.md) | `mcp__deckcraft` | 27 | 0 |
| [PdfCraft](https://github.com/CC-David-CC/pdfcraft/blob/3acb8cfc26ff1c131be6ebc01ed6919cf0d9125c/docs/browser-qcodex-179.md) | `mcp__pdfcraft` | 150 | 0 |
| [SolidCraft](https://github.com/CC-David-CC/solidcraft/blob/2e7e3ce57da8d89f142c91c407a4aa72b07aa1ce/docs/browser-qcodex-179.md) | `mcp__solidcraft` | 8 | 0 |
| [PhotoCraft](https://github.com/CC-David-CC/photocraft/blob/dd1d2983d1b3ed895c21dd9dcecaa2f6d592f03c/docs/browser-qcodex-179.md) | `mcp__photocraft` | 27 | 0 |
| [VectorCraft](https://github.com/CC-David-CC/vectorcraft/blob/85ce03cdc958608a619914ee14bd4ce01f7dccc5/docs/browser-qcodex-179.md) | `mcp__vectorcraft` | 1 | 0 |
| [CADCraft](https://github.com/CC-David-CC/cadcraft/blob/da2071336005b174f0fded453bf04c9858d612db/docs/browser-qcodex-179.md) | `mcp__cadcraft` | 5 | 0 |
| [OpenCADStudio](https://github.com/CC-David-CC/OpenCADStudio/blob/f5d4a9517cac49e2e130af7576b56cd1fbabb46e/docs/browser-qcodex-179.md) | `mcp__opencadstudio` | 5 | 0 |
| **Total app functions** | | **274** | **28** |

## Offered to the signed model

### `mcp__wordcraft`

[WordCraft](https://github.com/CC-David-CC/wordcraft/blob/faf29c1b4c1f91dc82b063f81518507b9f0e84d9/docs/browser-qcodex-179.md) has 20 functions in this namespace.

- `agent_folders`, `batch`, `click`, `execute`, `get_text`
- `insert_table`, `inspect_document`, `key`, `list_commands`, `list_documents`
- `new_document`, `open_document`, `parity`, `render_page`, `save_document`
- `screenshot`, `select_text`, `type_text`, `ui_inspect`, `undo_human_edit`

### `mcp__desktop`

[Desktop](https://github.com/CC-David-CC/desktop/blob/4c0513fc2aa65f7a539b4323a76184e9da2ff8f4/docs/browser-qcodex-179.md) has 5 functions in this namespace.

- `arrange_window`, `focus_window`, `launch_app`, `list_apps`, `list_windows`

### `mcp__files`

[Files](https://github.com/CC-David-CC/files/blob/c173c51e1d0ee371d1e14e4e25d7326a268b3674/docs/browser-qcodex-179.md) has 2 functions in this namespace.

- `convert_audio`, `open_document`

### `mcp__weather`

[Weather](https://github.com/CC-David-CC/pohoda/blob/9bfed0f1cabb172b922a9c6a0a4d156d658f4b28/docs/browser-qcodex-179.md) has 1 function in this namespace.

- `forecast`

## Additional namespaces in source review

### `mcp__gridcraft`

[GridCraft](https://github.com/CC-David-CC/gridcraft/blob/2a519b136ed08477e452ad5d5131e90e3608cef1/docs/browser-qcodex-179.md) has 23 functions in this namespace.

- `agent_folders`, `create_table`, `evaluate_formula`, `execute_command`, `filter`
- `format_range`, `get_cell`, `insert_chart`, `inspect_workbook`, `list_commands`
- `list_functions`, `list_windows`, `new_workbook`, `open_workbook`, `read_range`
- `redo`, `save_workbook`, `screenshot`, `select`, `set_cell`
- `sort_range`, `undo`, `write_range`

### `mcp__deckcraft`

[DeckCraft](https://github.com/CC-David-CC/deckcraft/blob/eee4da36a43671b9b7474cde9037d079dcc43f97/docs/browser-qcodex-179.md) has 27 functions in this namespace.

- `add_shape`, `add_slide`, `add_text_box`, `agent_folders`, `batch`
- `call_app`, `export`, `go_to_slide`, `insert_chart`, `insert_picture`
- `insert_table`, `inspect_document`, `inspect_slide`, `key`, `list_commands`
- `new_presentation`, `open_presentation`, `pointer`, `render_slide`, `run_command`
- `save_presentation`, `screenshot`, `select`, `select_tool`, `set_text`
- `type_text`, `undo_human_edit`

### `mcp__pdfcraft`

[PdfCraft](https://github.com/CC-David-CC/pdfcraft/blob/3acb8cfc26ff1c131be6ebc01ed6919cf0d9125c/docs/browser-qcodex-179.md) has 150 functions in this namespace.

- `accessibility_autotag_apply`, `accessibility_autotag_form_fields`, `accessibility_autotag_preview`, `accessibility_check`, `accessibility_figures`
- `accessibility_find_untagged`, `accessibility_fix`, `accessibility_layout_table_to_blocks`, `accessibility_mark_tag_artifact`, `accessibility_move_tag`
- `accessibility_set_alt`, `accessibility_set_tag_property`, `accessibility_tag_content`, `accessibility_tags`, `attachment_delete`
- `attachment_edit`, `bookmark_add`, `bookmark_delete`, `bookmark_from_structure`, `bookmark_from_text_styles`
- `bookmark_list`, `bookmark_move`, `bookmark_rename`, `bookmark_set_page`, `bookmark_set_style`
- `bookmark_suggest`, `comment_add`, `comment_delete`, `comment_edit`, `comment_image_preview`
- `comment_list`, `comment_lock`, `comment_mark`, `comment_popup`, `comment_reply`
- `comment_set_status`, `comments_copy`, `comments_hide`, `comments_paste`, `content_copy`
- `content_delete`, `content_list`, `content_update`, `doc_audit_redactions`, `doc_audit_space`
- `doc_backdrops`, `doc_background`, `doc_convert_colours`, `doc_fix_hairlines`, `doc_flatten`
- `doc_header_footer`, `doc_header_footers`, `doc_hidden_info`, `doc_info`, `doc_initial_view`
- `doc_inspect`, `doc_list`, `doc_open`, `doc_printer_marks`, `doc_remove_hidden`
- `doc_remove_marks`, `doc_revisions`, `doc_save_copy`, `doc_set_info`, `doc_watermark`
- `edit_redo`, `edit_undo`, `fill_sign_add`, `form_actions`, `form_add_field`
- `form_add_field_table`, `form_calculation_order`, `form_copy_field`, `form_delete_field`, `form_detect_fields`
- `form_fields`, `form_fill`, `form_focus`, `form_reset`, `form_set_props`
- `form_tab_order`, `image_edit`, `image_hit`, `layer_set`, `link_add`
- `link_delete`, `link_edit`, `link_list`, `links_from_urls`, `links_remove`
- `measure_angle`, `measure_area`, `measure_diameter`, `measure_distance`, `measure_info`
- `measure_list`, `measure_perimeter`, `measure_radius`, `measure_scale`, `measure_snap`
- `model_render`, `object_copy`, `object_list`, `object_move`, `object_paste`
- `page_add_text`, `page_delete`, `page_duplicate`, `page_enhance_camera`, `page_enhance_scan`
- `page_images`, `page_insert_blank`, `page_move`, `page_number`, `page_render`
- `page_reverse`, `page_rotate`, `page_set_box`, `page_show`, `page_template_set_hidden`
- `page_template_spawn`, `page_templates`, `page_transition_set`, `pdfa_convert`, `pdfa_verify`
- `print_readiness`, `redact_apply`, `redact_clear`, `redact_mark`, `render_preview`
- `sign_list`, `standards_remove_id`, `text_edit`, `text_edit_layout`, `text_extract`
- `text_find`, `text_fonts`, `text_lines`, `text_paragraphs`, `text_prepare`
- `text_replace`, `text_script`, `text_styles`, `text_word_count`, `ui_inspect`
- `ui_screenshot`, `ui_state`, `undo_human_edit`, `view_reading_colors`, `xfa_to_static`

### `mcp__solidcraft`

[SolidCraft](https://github.com/CC-David-CC/solidcraft/blob/2e7e3ce57da8d89f142c91c407a4aa72b07aa1ce/docs/browser-qcodex-179.md) has 8 functions in this namespace.

- `execute`, `inspect_design`, `measure`, `new_design`, `open`
- `redo`, `save`, `undo`

### `mcp__photocraft`

[PhotoCraft](https://github.com/CC-David-CC/photocraft/blob/dd1d2983d1b3ed895c21dd9dcecaa2f6d592f03c/docs/browser-qcodex-179.md) has 27 functions in this namespace.

- `agent_folders`, `command_batch`, `command_list`, `command_run`, `control_call`
- `doc_close`, `doc_export`, `doc_export_data_sets`, `doc_export_layers`, `doc_import_data_sets`
- `doc_inspect`, `doc_new`, `doc_open`, `doc_place`, `doc_replace_smart_object`
- `doc_save`, `doc_select`, `flip_copy`, `jobs_cancel`, `jobs_list`
- `render_preview`, `session_list`, `ui_inspect`, `ui_menu_invoke`, `ui_pointer`
- `ui_screenshot`, `ui_set`

### `mcp__vectorcraft`

[VectorCraft](https://github.com/CC-David-CC/vectorcraft/blob/85ce03cdc958608a619914ee14bd4ce01f7dccc5/docs/browser-qcodex-179.md) has 1 function in this namespace.

- `flip_copy`

### `mcp__cadcraft`

[CADCraft](https://github.com/CC-David-CC/cadcraft/blob/da2071336005b174f0fded453bf04c9858d612db/docs/browser-qcodex-179.md) has 5 functions in this namespace.

- `execute`, `inspect_drawing`, `new_drawing`, `open`, `save`

### `mcp__opencadstudio`

[OpenCADStudio](https://github.com/CC-David-CC/OpenCADStudio/blob/f5d4a9517cac49e2e130af7576b56cd1fbabb46e/docs/browser-qcodex-179.md) has 5 functions in this namespace.

- `execute`, `inspect_drawing`, `new_drawing`, `open`, `save`
