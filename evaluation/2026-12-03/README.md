# Hosted evaluation and claim check, Dec 3, 2026

Both runs used the hosted app at commit `96b0c7f` (PRs #30 and #31 deployed), the real embedding model (all-MiniLM-L6-v2) and `openai/gpt-oss-20b` on Groq. They ran in the server container with `scripts/evaluate.py --answers --k 5` and `--k 10`, and the raw output is in the two folders here. Answers are generated from the hybrid (meaning plus exact words) results, the same retrieval the app uses. The app itself sends 8 passages.

## Restart check (observed hosted)

The Dec 3 deploy rebuilt and recreated the container on the existing `rag-data` volume. Afterwards `/health` returned `{"sessions": 6, "chunks": {"exchange": 125, "fixed": 78}, "startup_import": {"unchanged": 6}}`. Those counts match what the six transcripts produce when chunked from scratch (125 and 78, checked locally), so every session survived the restart and the repeated import added no duplicates.

## Retrieval: top 5 vs top 10 (hybrid)

Partial recall = expected sessions found / expected sessions.

| Question | Top 5 | Top 10 |
| --- | --- | --- |
| Q1 sertraline | 3/4 (missing S05) | 4/4 |
| Q2 trouble sleeping | 2/2 | 2/2 |
| Q3 sister | 4/4 | 4/4 |
| Q4 coping strategies | 2/5 (missing S02, S04, S06) | 4/5 (missing S02) |
| Q5 diagnosis (unanswerable) | none expected | none expected |
| Q6 panic attacks | 2/3 (missing S01) | 3/3 |
| **Total** | **13/18** | **17/18** |

Sessions found at 10 but not at 5 are limit misses; S02 for Q4 is a retrieval miss because it is outside the top 10. The app's setting of 8 sits between the two. At 10, three of six answers (Q4 to Q6) hit the 25-second answer deadline and showed "didn't respond in time," so sending more passages has a real cost on the free model tier. I'm keeping 8.

## Claim check (by hand)

Each sentence that cites a passage was read against that passage. "Supported" means the passage says it; a sentence that adds a detail from somewhere else counts as not supported.

### Top 5

| Q | Sentence (shortened) | Cited | Supported? |
| --- | --- | --- | --- |
| Q1 | Prescribed by Dr. Patel, lowered her baseline panic and helped her sleep | S03-C005 | **No.** S03-C005 covers the prescription; the panic and sleep effects are in S06-C010 |
| Q1 | Side effects cleared; seemed to reduce anxiety at work | S04-C001, S04-C015 | Yes |
| Q1 | In session 6, sertraline lowered her panic and made the day manageable | S06-C010 | Yes |
| Q2 | Had trouble sleeping; medication helped her sleep through the night | S06-C010 | Yes, but it leaves out S02 ("up until 3 a.m.") and S05, which were retrieved |
| Q3 | She and Ashley are usually close; Ashley is who she vents to | S01-C010 | Yes |
| Q3 | Upset about a massive blowup with Ashley on Sunday | S04-C002 | Yes, but it stops at the argument and leaves out the S06 reconciliation, which was retrieved |
| Q4 | Breathing on the highway felt like a squirt gun on a house fire | S03-C009 | Yes |
| Q4 | 4-4-6 breathing in the conference room, hands didn't go numb | S05-C007 | Yes |
| Q4 | Journaling helped her avoid spiraling at night | S05-C012 | **No.** The passage says she tried journaling instead of spiraling, not that it helped |
| Q4 | Went back to her desk and got through the afternoon | S05-C008 | Yes |
| Q5 | "The transcripts don't mention this." | none | Correct (no diagnosis in any transcript) |
| Q6 | Reported three panic attacks | S03-C002, S05-C004 | Yes (S05-C004 says "third panic attack") |

**Top 5: 9 of 11 cited sentences supported (82%).**

### Top 10 (three answers timed out)

| Q | Sentence (shortened) | Cited | Supported? |
| --- | --- | --- | --- |
| Q1 | Prescribed a low dose; lowered baseline panic and helped her sleep | S03-C005, S06-C010 | Yes |
| Q1 | Side effects cleared; on it for a little over two weeks | S04-C001 | **No.** "A little over two weeks" is from S05-C002, which isn't cited |
| Q2 | "Barely sleeping," anxiety medication "just to survive my job" | S04-C005 | Yes |
| Q2 | "Up until 3 a.m." staring at the ceiling | S02-C004 | Yes, in the right session |
| Q2 | Sertraline "finally fixed my sleep"; asleep before midnight | S06-C010, S05-C002 | Yes, but written as `[S06-C010, S05-C002]`, which the app doesn't turn into links or check |
| Q3 | The relationship has become strained | S04-C006, S04-C002 | Only for session 4; it misses the S06 reconciliation |
| Q3 | Ashley got defensive and said she never hears her; not spoken since | S04-C006 | **No.** Ashley says Jenny never tells her anything |
| Q3 | The argument was about anxiety and work stress, and she apologized | S04-C006, S04-C002 | **No.** No cited passage says she apologized |

**Top 10: 5 of 8 cited sentences supported (63%), plus 3 timeouts.**

## What this shows

- Q2 at top 10 placed "3 a.m." in session 2, which is where Ann's review (#21) found it misattributed before. That is one run, not proof the fix works.
- None of the 5 unsupported sentences contains a number or session that the new check could catch, so no warnings appeared. The check from #31 only catches that kind of detail, and this run confirms that limit.
- Two answers were incomplete even though the right passages were retrieved (Q2 and Q3 at top 5), so missing information is an answer-step problem as well as a retrieval one.
- Comma-separated citations like `[S06-C010, S05-C002]` aren't parsed. That is a small bug to fix next.
