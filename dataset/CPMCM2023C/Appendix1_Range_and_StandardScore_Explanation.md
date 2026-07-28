<output>
# Appendix 1: Explanation of Range and Standard Score

This document directly transcribes the content originally used for problem-solving in `Data Files/Definition of Range and Calculation Method of Standard Scores.docx` into text and formula explanations, no longer relying on the original docx layout.

## 1. Definition of Range

Range refers to the difference between the maximum and minimum values within the same set of data.

In this problem, "the same set of data" refers to the collection of scores given by multiple experts for the same work at the same review stage.

## 2. Calculation of Standard Score

For the scores given by a particular expert, suppose there are `n` samples:

`a_1, a_2, ..., a_n`

Different experts may have different numbers of samples.

The mean of the expert's rating sample is:

`a_bar = (1 / n) * sum_{k=1..n} a_k`

The standard deviation of the expert's rating sample is:

`s = sqrt((1 / (n - 1)) * sum_{k=1..n} (a_k - a_bar)^2)`

The standard score corresponding to the `k`-th sample is:

`x_k = 50 + 10 * (a_k - a_bar) / s`

## 3. Rules for Aggregating Scores from Two Stages

For works that only participate in the first stage of review:

- The final score is the average of the standard scores given by 5 experts.
- Ranking is based on this average.

For works that participate in both stages:

- The first-stage score is the average of the standard scores from 5 experts.
- The second-stage score is the sum of the standard scores given by 3 experts.
- For a few works with a large range in the second stage, necessary adjustments may be made according to the problem statement; after adjustment, the original standard score is replaced with the reconsideration score.
- The final score is "the average standard score of the first stage + the sum of the adjusted standard scores of the 3 experts in the second stage".
- Works that participate in the second stage are ranked overall ahead of works that only participate in the first stage.
</output>