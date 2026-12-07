# Salience scoring

nox-mem computes a salience score for search candidates. The formula is
additive (not multiplicative: stacked multipliers are poison):

salience = 0.55*importance + 0.15*recency + 0.10*pain + 0.20*access

- importance: set on the chunk, or a prior by chunk type
- recency: decay with a half-life set by the chunk type
- pain: severity weight, 0.1 trivial to 1.0 production outage
- access: how often the chunk was retrieved, on a log scale

By default the score is computed and reported but does not change the ranking
(NOX_SALIENCE_MODE=shadow). Set NOX_SALIENCE_MODE=active to add it to the
search score as a bounded delta.
