# MQTT witness pilot — trial

| Branch | Rep | Functional | Candidate |
|---|---:|---|---|
| b1 | 1 | True | True |
| f | 1 | True | True |
| f | 2 | True | True |
| b1 | 2 | True | True |

Queue success is not delivery. Same-connection subscriber witnesses complete payloads; no durable-storage/external-consumer claim.
TCP1883 unchanged, not TLS evidence. No honeydata substitution, no A isolation proof.
All failures retained, no automatic next phase/import. KS descriptive only.
