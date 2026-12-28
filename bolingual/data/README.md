# Benchmark data

The benchmark derives from Mitesh Khapra's [Xlit-Crowd](https://github.com/anoopkunchukuttan/crowd-indic-transliteration-data)
corpus ([Khapra et al., LREC 2014](https://aclanthology.org/L14-1713/)).
The corpus and derived benchmark use [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

Bolingual cleans Roman spellings, selects the most frequent spelling for each
Hindi input, breaks ties alphabetically and retains the pairs whose selected
spelling appears in CMUdict. It adds vote counts, spelling keys and a split
into development and test queries.
