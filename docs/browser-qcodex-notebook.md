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
An isolated browser-Python test confirmed that an agent-run cell can display
the PNG plot after the graph update. The agent's `read_output` is plain text
and does not let it see the image. Live qualification of the graph update is
still pending.

On December 22, 2026 a registered synthetic QCodex session used eight paired
Notebook calls and read back `24` from a two-cell calculation. A separate
synthetic notebook was saved to Files, downloaded and reopened. A fresh guest
terminal was checked for the worked guidance. The model-created project was
not saved in that test. Notebook startup also emitted a nonfatal unhandled
`undefined` rejection; the editor and the tested workflow continued.

The tested viewer is
`ddabd9a622567f15da12b69fef0821ae1208c49ddd70544e1ad1479f69b4fc87`.
The API test account's charges reconciled, but an earlier fixed 400,000-token
combined-grant assertion did not pass. Grant limits need separate qualification.

See the [browser integration and worked calls](https://github.com/CC-David-CC/webos-qcodex/blob/webos/browser-179-notebook-live-base/docs/notebook-integration.md)
and the separate [native desktop prototype](https://github.com/CC-David-CC/codex/tree/qcodex/notebook-mcp/qcodex/examples/notebook).
