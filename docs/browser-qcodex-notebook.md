# Browser QCodex and Python Notebook

On ksu.codes, open **Python Notebook (JupyterLite + Pyodide)** and **qcodex**
in the same workspace. Ask QCodex to work in the open notebook. It discovers
the `mcp__notebook__*` functions and can list, read, write, insert, delete and
run cells and read plain-text output. Cell IDs and revisions protect against
acting on an outdated notebook. The browser guidance includes a worked
two-cell calculation.

The notebook currently needs an eligible selected Python code cell and a
running Python kernel. Use **File → Save to My files** in Notebook to save a
new notebook. An already linked notebook uses its existing autosave behavior.
The browser MCP provider does not yet expose a save-copy function.

A graph teaching example uses Matplotlib to plot plant height against time.
An isolated browser-Python test confirmed that an agent-run cell displays a PNG
plot. On the live site, QCodex wrote and ran the graph cell, and a separate
browser test of the deployed output filter confirmed the image rendered.
The `mcp__notebook__read_plot` function shares a selected PNG with a vision-capable
model. `read_output` remains plain text. A live synthetic session using
`qwen4-llm-49-gpu` created a graph, called `read_plot` and correctly read a
randomly selected value from the image. This is one test, not a guarantee
of accuracy for every graph or model.

On December 22, 2026 a registered synthetic QCodex session used eight paired
Notebook calls and read back `24` from a two-cell calculation. A separate
synthetic notebook was saved to Files, downloaded and reopened. A fresh guest
terminal was checked for the worked guidance. The model-created project was
not saved in that test. Notebook startup also emitted a nonfatal unhandled
`undefined` rejection; the editor and the tested workflow continued.

The tested viewer is
`617134d65db1e56d10acab1f309d40b6fc387628a4752a76f871d01a59c10a8d`.
The API test account's charges reconciled, but an earlier fixed 400,000-token
combined-grant assertion did not pass. Grant limits need separate qualification.
Two later synthetic graph-test requests had completed worker execution but
were still awaiting worker receipts and settlement when checked. The service
owner has been notified.

See the [browser integration and worked calls](https://github.com/CC-David-CC/webos-qcodex/blob/webos/browser-179-notebook-live-base/docs/notebook-integration.md)
and the separate [native desktop prototype](https://github.com/CC-David-CC/codex/tree/qcodex/notebook-mcp/qcodex/examples/notebook).
