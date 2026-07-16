# Data model

The fictional files in `examples/fictional-candidate/` are canonical examples.

Every role needs a stable `id`, exact `title`, employer, location, dates, and context. Every achievement needs a stable `id`, a `role_id`, an evidence statement, verified metrics, source notes, and `needs_verification`.

Resume bullets may be strings or objects. Objects are preferred:

```json
{
  "text": "Reduced processing time 31% by redesigning intake rules across four service teams, cutting median turnaround from 13 days to 9 days.",
  "source_ids": ["ach_001"]
}
```

`source_ids` must resolve to achievements and must support the claim. Keyword coverage never authorizes a claim by itself.
