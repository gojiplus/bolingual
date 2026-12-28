# Hindi-English sound matching experiment

The test split contains 740 queries. Each method searches the same
2,673 English answers from both splits. The phonetic and
hybrid methods rerank the first 200 spelling matches
(orthographic weight 0.5, schwa cost 0.3).
MRR averages the reciprocal of the answer's rank, with zero for a miss.

| Method | Top-1 | Top-5 | Top-10 | MRR |
|---|---:|---:|---:|---:|
| Orthographic | 53.1% | 70.1% | 74.3% | 0.609 |
| Phonetic | 61.9% | 79.1% | 82.3% | 0.694 |
| Hybrid | 70.3% | 82.0% | 84.2% | 0.757 |

The spelling keys of the Romanized query and the English answer differ for 639 queries.

| Method | Top-1 | Top-5 | Top-10 | MRR |
|---|---:|---:|---:|---:|
| Orthographic | 46.8% | 65.4% | 70.3% | 0.552 |
| Phonetic | 59.5% | 76.7% | 80.0% | 0.669 |
| Hybrid | 66.7% | 79.3% | 81.8% | 0.725 |

### Examples where the hybrid rank improves

| Hindi | Answer | Orthographic rank | Hybrid rank |
|---|---|---:|---:|
| सर्किट्स | circuits | 164 | 1 |
| कैम | came | 126 | 1 |
| न्यू | new | 122 | 1 |
| थैचर | thatcher | 116 | 1 |
| डेटन | dayton | 104 | 1 |
