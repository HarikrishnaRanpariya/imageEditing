---
description: "Build this week's Ravi Sabha screen pack (from the cue sheet if available)"
agent: event-producer
argument-hint: "[cuesheet URL] [date] [extra topics]"
---
Build the Ravi Sabha screen pack. Cue sheet / notes: ${input:cuesheet:http://10.102.20.197:4001/cuesheet/ or leave blank}

Use `scripts/make-ravi-sabha` (date = today if Sat/Sun else next Sunday), keep text minimal, review the pack preview,
fix any QA fail, and give me the file links per segment.
