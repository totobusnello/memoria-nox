# Salience scoring

nox-mem computes a salience score for every memory chunk. The formula is
additive (not multiplicative: stacked multipliers are poison):

salience = 0.55*importance + 0.15*recency + 0.10*pain + 0.20*access

- importance: how central the fact is to the corpus
- recency: exponential decay over time, with a half-life set by the chunk type
- pain: severity weight, 0.1 trivial to 1.0 production outage
- access: whether the chunk has been retrieved before

By default the score is computed and reported but does not change the ranking
(NOX_SALIENCE_MODE=shadow). Set NOX_SALIENCE_MODE=active to add it to the
search score as a bounded delta.
