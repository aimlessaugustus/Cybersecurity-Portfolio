# Writing Reports on Security Incidents

## Introduction to Technical Writing

There are three things to consider when writing a technical report:

- Audience: Knowing who will read the content will determine the details that need to be included. For instance, when writing an incident report for a CEO, MITRE techniques may be meaningless for them compared to a report for a technical stakeholder.
- Flow: The report needs to have a sensible flow, regardless of who it is going to.
- Intelligibility: The sentences used should be understandable by the reader. There shouldn't be complex, inverted sentences.

## Reporting Standards

A reader must be able to tell whether the information that they need is contained in a report or not.

- An executive summary section should be included in the report to write a summary of the incident without mentioning cyber security techniques.
- The report should proceed according to a certain timeline. It should be stated step by step, including what the attackers and SOC team did on each day.
- The report should be written such that the technical details can be repeated. This will help analysts reading the report respond to future incidents of a similar nature.
- The subject of the report content should be fixed, and redundant details should be excluded to keep things understandable.

## Reporting Style

- Reports should be written in past tense.
- Report sentences should be short and concise.
- Share important details, such as the type of malware and affected IPs so that a SOC team can act properly.
- Focus the report only on events that took place, rather than what didn't occur. For instance, unless there is a special reason, don't mention not preforming memory analysis if none took place.
- When using abbreviations for the first time, they should be written out fully.
- Use words consistently. If "host" is used, do not refer to it as an endpoint later.

## Report Formatting

- The same format should always be used for dates. If 07/12/2026 is specified, the format should be used for the entire report without deviation. Timezone information should be shared when reporting, and the timezone should remain consistent throughout the entire report.
- The font should be readable, formal and consistently used.
- Tables can be used to display content with more than one feature, such as hostname and IP address.
- If detailed information about data is shared, the details should be added for all data. For instance, if a SHA 256 hash of an executable is added to the report, alongside the file name, creation date and path information, then the same should be used for other files used by the attacker.
- Bulleted or numbered lists can be included when paragraphs don't need or want to be written.

## Report Templates

These are elements that should be included within a report template.

### Table of Contents

Specifies the content of the report. This can be used to quickly find a particular part of a report.

### Incident Background

This section explains who an incident is detected, what is detected first, and what actions are taken. Time information should also be shared while describing events. It doesn't need to be too long - ideally a few paragraphs.

### Findings

This is the section where findings detected during the investigation are explained.

### Recommendations

Long and short term recommendations are made here. This section is important for people who aren't subject experts.

### Timeline

This is the section where events are sorted by time. Focus only on the important parts of the event. Quickly convey how and what time the event occurred in general.

Time formats used during this section should be fixed.

### Appendices

Used for long listings, such as when a list is more than one page and could affect readability. This could be the IP list that an attacker is port scanning.
