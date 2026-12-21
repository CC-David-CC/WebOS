# Browser QCodex app tools

## Menu selection in the catalog build

The [client](https://github.com/CC-David-CC/webos-qcodex/blob/d990c6ce3e3a3958632e51703424b61ece7c81297fe683827d387245e0d2d067/docs/browser-qcodex-179.md) selects whole app namespaces for each request. In the five-editor profile the common set includes Desktop, Weather, Files and the four catalog functions. The [relay](https://github.com/CC-David-CC/webos-qcodex/blob/e28978e3bc41d4901acadaa2b10af3a6979f4452c312477a58f73ce3805c1c53/server/__init__.py) knows 278 app functions in 13 namespaces. The selected five-editor profile makes 240 available in nine namespaces. The ARM64 client supplies a separate 13 terminal functions.

| Example request | App functions | Including the terminal |
| --- | ---: | ---: |
| Ordinary chat | 12 | 25 |
| Work in WordCraft | 32 | 45 |
| Work in GridCraft | 35 | 48 |
| Work in DeckCraft | 39 | 52 |
| Work in PdfCraft | 162 | 175 |
| Work in SolidCraft | 20 | 33 |
| Use WordCraft and GridCraft | 55 | 68 |
| Compare every app and tool | 240 | 253 |

Use `mcp__catalog__app_index` for launchable apps and registered services, `mcp__catalog__find_tools` to search across namespaces, `mcp__catalog__describe_tool` for an exact schema and `mcp__catalog__load_apps` to request complete app groups. Follow the returned offset until the result is complete. Apps with no tools can still appear in the launcher.

One request may offer up to 1,024 functions. A single assistant response can contain up to 128 calls. The browser directory indexes up to 32,768 app functions plus its own four tools. Large comparisons can return a read-only reference, followed by descriptions, names or pages as space permits. Check the reported coverage before describing an answer as complete.

### Which apps can the assistant use?

Viewer `daa756588e8b` listed 182 launchable apps and two services for the signed test account. WordCraft, GridCraft, DeckCraft, PdfCraft, SolidCraft, Files and Weather supplied commands. The two services were Desktop and Catalog. The signed directory check verified the tool counts and representative schemas. The [editor checks](QCODEX-EDITOR-RELEASES.md) exercised specific tasks.

## Earlier signed profile on 21 December 2026

The signed ARM64 guest on viewer `44d8252d` offered **236 app functions** in eight namespaces and 13 `mcp__codex_tui` functions. This makes 249 namespaced functions in those requests. The larger source review includes 274 app functions in twelve namespaces. Each count describes declarations. Only the workflows in the [release record](QCODEX-EDITOR-RELEASES.md) were exercised with a live model.

## Read a tool name

For example, `mcp__wordcraft__save_document` has namespace `mcp__wordcraft` and function `save_document`. The same short name can have different meanings in different apps. `mcp__files__open_document` opens a file through Files. `mcp__wordcraft__open_document` belongs to the linked WordCraft editor. Keep both fields when matching calls and results. See [the naming standard](mcp-tools.md).

The [signed service](https://github.com/CC-David-CC/webos-qcodex/blob/bdaf1f20dc67f981c8cf9005e5ef1b9abb65c3a85404e375b59053a0679414ab/server/__init__.py) verifies the complete tool set for each approved namespace. The [inference adapter](../scripts/webos_inference/chat_tools.py) allows up to 1,024 function definitions on a request and up to 128 calls in an assistant message. History, tool descriptions, schemas, images and output all consume capacity. A large catalog can exhaust a model’s context before either count is reached.

| Component guide | Namespace | In review | Offered on `44d8252d` |
| --- | --- | ---: | ---: |
| [WordCraft](https://github.com/CC-David-CC/wordcraft/blob/a6de87bc1fcc2012ad259b0f0c6dd8079bc0dba7/docs/browser-qcodex-179.md) | `mcp__wordcraft` | 20 | 20 |
| [Desktop](https://github.com/CC-David-CC/desktop/blob/4c0513fc2aa65f7a539b4323a76184e9da2ff8f4/docs/browser-qcodex-179.md) | `mcp__desktop` | 5 | 5 |
| [Files](https://github.com/CC-David-CC/files/blob/c173c51e1d0ee371d1e14e4e25d7326a268b3674/docs/browser-qcodex-179.md) | `mcp__files` | 2 | 2 |
| [Weather](https://github.com/CC-David-CC/pohoda/blob/9bfed0f1cabb172b922a9c6a0a4d156d658f4b28/docs/browser-qcodex-179.md) | `mcp__weather` | 1 | 1 |
| [GridCraft](https://github.com/CC-David-CC/gridcraft/blob/a21c05712240c7e2e2139aaeeefc18c00c5b410a/docs/browser-qcodex-179.md) | `mcp__gridcraft` | 23 | 23 |
| [DeckCraft](https://github.com/CC-David-CC/deckcraft/blob/1d4c91d86ab860c71001a024dcfb61c1923bf0df/docs/browser-qcodex-179.md) | `mcp__deckcraft` | 27 | 27 |
| [PdfCraft](https://github.com/CC-David-CC/pdfcraft/blob/76077d486a0c0ee8fb71869b949afa0a1172a33f/docs/browser-qcodex-179.md) | `mcp__pdfcraft` | 150 | 150 |
| [SolidCraft](https://github.com/CC-David-CC/solidcraft/blob/1346b47ac333bac45882d8970d537ff1d48a6571/docs/browser-qcodex-179.md) | `mcp__solidcraft` | 8 | 8 |
| [PhotoCraft](https://github.com/CC-David-CC/photocraft/blob/dd1d2983d1b3ed895c21dd9dcecaa2f6d592f03c/docs/browser-qcodex-179.md) | `mcp__photocraft` | 27 | 0 |
| [VectorCraft](https://github.com/CC-David-CC/vectorcraft/blob/85ce03cdc958608a619914ee14bd4ce01f7dccc5/docs/browser-qcodex-179.md) | `mcp__vectorcraft` | 1 | 0 |
| [CADCraft](https://github.com/CC-David-CC/cadcraft/blob/da2071336005b174f0fded453bf04c9858d612db/docs/browser-qcodex-179.md) | `mcp__cadcraft` | 5 | 0 |
| [OpenCADStudio](https://github.com/CC-David-CC/OpenCADStudio/blob/f5d4a9517cac49e2e130af7576b56cd1fbabb46e/docs/browser-qcodex-179.md) | `mcp__opencadstudio` | 5 | 0 |
| **Total app functions** | | **274** | **236** |

## Offered to the signed model

### `mcp__wordcraft`

[WordCraft](https://github.com/CC-David-CC/wordcraft/blob/a6de87bc1fcc2012ad259b0f0c6dd8079bc0dba7/docs/browser-qcodex-179.md) has 20 functions in this namespace.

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

### `mcp__gridcraft`

[GridCraft](https://github.com/CC-David-CC/gridcraft/blob/a21c05712240c7e2e2139aaeeefc18c00c5b410a/docs/browser-qcodex-179.md) has 23 functions in this namespace.

- `agent_folders`, `create_table`, `evaluate_formula`, `execute_command`, `filter`
- `format_range`, `get_cell`, `insert_chart`, `inspect_workbook`, `list_commands`
- `list_functions`, `list_windows`, `new_workbook`, `open_workbook`, `read_range`
- `redo`, `save_workbook`, `screenshot`, `select`, `set_cell`
- `sort_range`, `undo`, `write_range`

### `mcp__deckcraft`

[DeckCraft](https://github.com/CC-David-CC/deckcraft/blob/1d4c91d86ab860c71001a024dcfb61c1923bf0df/docs/browser-qcodex-179.md) has 27 functions in this namespace.

- `add_shape`, `add_slide`, `add_text_box`, `agent_folders`, `batch`
- `call_app`, `export`, `go_to_slide`, `insert_chart`, `insert_picture`
- `insert_table`, `inspect_document`, `inspect_slide`, `key`, `list_commands`
- `new_presentation`, `open_presentation`, `pointer`, `render_slide`, `run_command`
- `save_presentation`, `screenshot`, `select`, `select_tool`, `set_text`
- `type_text`, `undo_human_edit`

### `mcp__pdfcraft`

[PdfCraft](https://github.com/CC-David-CC/pdfcraft/blob/76077d486a0c0ee8fb71869b949afa0a1172a33f/docs/browser-qcodex-179.md) has 150 functions in this namespace.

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

[SolidCraft](https://github.com/CC-David-CC/solidcraft/blob/1346b47ac333bac45882d8970d537ff1d48a6571/docs/browser-qcodex-179.md) has 8 functions in this namespace.

- `execute`, `inspect_design`, `measure`, `new_design`, `open`
- `redo`, `save`, `undo`

## Additional namespaces in source review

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
