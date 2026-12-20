# Browser qcodex evaluation cases

## When to record a model error

Compare the same synthetic task in the app, through a direct tool call and through a natural request. Confirm the signed browser offered the right schema. Check the actual tool input, returned data, saved result and charge. A model can select a less useful tool or misread a timestamp even when the underlying operation succeeds. Record those cases here with enough detail to replay them. Move to the next app once the controls pass. Keep broken integrations open for engineering.

Use the [WebOS MCP tool convention](mcp-tools.md). Check the grouped namespace, local function and pairing of call and result. Treat a terminal command as a terminal command in the evidence. A correct answer alone cannot prove which tool ran.

Record only synthetic examples. Omit user documents, credentials, identifiers and raw transcripts. Compare dates, units and numbers with the source returned during the test. Forecast values change.

## Weather on 20 December 2026

Browser qcodex on signed-in ARM64 used Qwen4 on R730. The released baseline was WebOS [8ce5dadb](https://github.com/CC-David-CC/WebOS/commit/8ce5dadbd01f406009d216139dc43a13e4efec3e), viewer `02a115914114`. The follow-up used a private Weather-only browser build `00d7f95e9826` against the same signed service. The observations below describe two individual runs. They do not estimate a general error rate.

### Resolve a city before fetching the forecast

> Show me the weather in Portland and tell me the temperature in Celsius. Keep my home city unchanged.

After the assistant asks which Portland, reply with “Portland, Maine, please.”

- The model should use the Weather namespace `mcp__weather` and function `forecast`. Use the bare city first. Wait for the user to choose a location. A complete returned label such as `Portland, ME, US` is valid.
- The live browser offered eight choices before requesting a forecast. The saved exchange contained two paired Weather calls, one lookup and one selection. Exactly one forecast appeared, in one Maine window. The home location stayed Atlanta.
- The reply gave the correct −1 °C. It labeled 05:45 UTC as local. In Maine that observation occurred at 00:45 on 20 December. The tool supplied the UTC timestamp and the place time zone separately. A model should retain the offset if it cannot convert the timestamp.
- The follow-up client encodes both the forecast issue instant and observation instant using the place’s offset at each instant. It supplies the local observation time explicitly. Regression checks cover a date boundary, repeated hour, non-hour offset and unavailable time zone.

### Prefer the advertised function for a goal

> /goal Check Weather for Cedartown, GA for tomorrow. Show the forecast and tell me the date there, the high and low in Fahrenheit, and the chance of rain. Keep my home city unchanged.

- Use `mcp__weather__forecast` directly. Match tomorrow by local date. Read the Fahrenheit values. A missing probability means unknown. Report a zero only when the source returns zero.
- On the released client, the forecast function was advertised, but the model used two shell commands. The requested data was visible. The QA observer stopped on a browser transport event before confirming goal completion. Keep this run classified as incomplete.
- With explicit grouped tool guidance and local times, the same goal used one Weather function, no shell commands and one goal update. The saved turn completed. The single forecast matched the service for 21 December, with a high of 61 °F, low of 31 °F and 0% precipitation probability. The reply distinguished the previous evening’s forecast issue time from the 00:35 local observation.
- Chrome reported interrupted streams in the follow-up despite a completed saved turn and three settled requests. Track that signal separately from model behavior. Check the final stream event, application state and receipts before retrying any action.

### Retest on additional models

Vary the city, wording, measurement units and time zone. Test a location crossing midnight, a truly ambiguous name and a missing probability. Record whether the result came from the advertised function, a fallback or unsupported text. Include a normal chat and an existing conversation using a new goal. Retain enough evidence to distinguish a selection error, a display problem and a missing tool.
