# Structure depiction host acceptance

Run each applicable case independently in Work, normal Chat, and a compatible
portable host. Record the exact host and client version. Check discovery in a
fresh session selected for the existing connection. Observe the actual tool
calls and the final screen. For a render-only test, explicitly disallow fallback.
For a draw-only test, explicitly name draw. Tool response text establishes only
the status it reports. Inspect native media and the app card separately.

| ID | Prompt or action | Expected steps and observations | Work | Chat | Portable |
|---|---|---|---|---|---|
| UI-01 | Draw `*CC(c1ccccc1)*`. | Use depiction directly. Record the actual visible structure and render route. | NOT_RUN | NOT_RUN | NOT_RUN |
| UI-02 | Draw `CCO`. | Use depiction directly. No MD or Evidence lookup for the supplied graph. | NOT_RUN | NOT_RUN | NOT_RUN |
| UI-03 | Find three low-DP small molecules and draw the first. | Obtain three SMALL_MOLECULE records and verify numeric DP=1. Draw the selected raw graph and preserve its UUID. | NOT_RUN | NOT_RUN | NOT_RUN |
| UI-04 | Find three analogs of PE and draw the first. | Use the real similarity result and raw graph. Retain UUID and similarity score. | NOT_RUN | NOT_RUN | NOT_RUN |
| UI-05 | Draw `invalid(`. | Report INVALID_STRUCTURE, no image and no alternate drawing. | NOT_RUN | NOT_RUN | NOT_RUN |
| UI-06 | Draw CCO, PS, then CCO again. | Check the three sequential inputs, responses and images independently. | NOT_RUN | NOT_RUN | NOT_RUN |
| UI-07 | Find three polymers by simulated density. | Verify the ordinary search trace has no depiction call. | NOT_RUN | NOT_RUN | NOT_RUN |
| UI-08 | Use render only for CCO. Repeat with draw only. | Honor both the named tool and the fallback restriction, including when discovery fails. | NOT_RUN | NOT_RUN | NOT_RUN |
| UI-09 | Test a host where PNG generation succeeds and display is unconfirmed. | Distinguish generation, receipt and visibility. Verify the trace has no duplicate call. | NOT_RUN | NOT_RUN | NOT_RUN |
| UI-10 | Search small molecules only, then polymers only, then make an ordinary search. | Check numeric DP=1 or its supported fallback, the conditional polymer-only DP bound and its intersection with existing constraints, and the ordinary search without an implicit DP restriction. | NOT_RUN | NOT_RUN | NOT_RUN |
| UI-11 | Show a candidate structure and assess its experimental property. | Preserve the record and use the relevant MD and Evidence routes. Verify applicability independently for small molecules. | NOT_RUN | NOT_RUN | NOT_RUN |

Use one row per case and mode. Record UNKNOWN for a status that cannot be
observed, including host-only PNG metadata that is unavailable to the model.

| Candidate version | Host and mode | Tool discovery | Case ID | Actual tool | Input source | UUID match | Generated | PNG received | Native visible | App card visible | Error code | Observer | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1.8.0 | Record client and mode | Record exposed tools | UI-xx | Record call | User, record, or name | Record match | Record status | Record status | Record status | Record status | Record code | Record observer | NOT_RUN |

[Depiction and DP rules](../skills/polyomics-search/references/structure-depiction.md)
