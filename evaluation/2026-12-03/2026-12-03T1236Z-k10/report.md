# Evaluation run 2026-12-03T1236Z-k10

- Retrieved passages per question (k): 10
- Embedding model: all-MiniLM-L6-v2 (Chroma default, ONNX)
- Answer model: openai/gpt-oss-20b
- Answers are written from the hybrid passages, as in the app.
- Sessions indexed: 6
- Context: the passages below are exactly what was sent to the model. The transcripts are fictional, so nothing was redacted.

## Partial recall (expected sessions found / expected)

| # | Hybrid (the app's default) | Keyword | Vector, exchange chunks | Vector, fixed chunks |
| --- | --- | --- | --- | --- |
| Q1 | 4/4 | 4/4 | 4/4 | 4/4 |
| Q2 | 2/2 | 1/2, missing S02 | 2/2 | 2/2 |
| Q3 | 4/4 | 3/4, missing S06 | 3/4, missing S05 | 4/4 |
| Q4 | 4/5, missing S02 | 4/5, missing S02 | 3/5, missing S02, S04 | 4/5, missing S02 |
| Q5 | 10 passages returned (none expected) | 0 passages returned (none expected) | 10 passages returned (none expected) | 10 passages returned (none expected) |
| Q6 | 3/3 | 3/3 | 3/3 | 3/3 |

## Q1 (Exact term): Has the client mentioned sertraline?

Expected sessions: S03, S04, S05, S06

- **hybrid:** S03-C005 (0.0323), S04-C015 (0.032), S06-C010 (0.0318), S04-C001 (0.0315), S03-C006 (0.0308), S03-C017 (0.0308), S05-C002 (0.0299), S03-C015 (0.029), S06-C006 (0.0147), S03-C012 (0.0145)
- **keyword:** S06-C010 (2.8439), S04-C015 (2.8092), S03-C005 (2.7753), S03-C017 (2.7587), S04-C001 (2.726), S03-C006 (2.6941), S05-C002 (2.6174), S03-C015 (2.4372)
- **vector:** S03-C005 (0.6494), S04-C001 (0.6446), S04-C015 (0.538), S03-C006 (0.5297), S06-C010 (0.5008), S03-C017 (0.4936), S05-C002 (0.4782), S06-C006 (0.3713), S03-C012 (0.3318), S03-C015 (0.322)
- **vector_fixed:** S03-F004 (0.625), S04-F001 (0.5905), S05-F001 (0.534), S03-F011 (0.5005), S06-F006 (0.4782), S04-F010 (0.4722), S06-F004 (0.3083), S03-F012 (0.2979), S03-F008 (0.2949), S03-F001 (0.2928)

**Answer:**

> Yes. The client said she was prescribed a low dose of sertraline and that it lowered her baseline panic and helped her sleep. She also noted that the medication’s side effects had cleared up and that she had been on it for a little over two weeks. [S03-C005] [S04-C001] [S06-C010]


**Claim sheet** (fill in by reading each cited passage):

| Claim | Cites | Supported? | Note |
| --- | --- | --- | --- |
| Yes. | none |  |  |
| The client said she was prescribed a low dose of sertraline and that it lowered her baseline panic and helped her sleep. | none |  |  |
| She also noted that the medication’s side effects had cleared up and that she had been on it for a little over two weeks. | S03-C005, S04-C001, S06-C010 |  |  |

<details><summary>Context sent to the model</summary>

```text
[S03-C005] (session 3, 2026-09-21, starts 00:01:54)
[00:01:54] Dr. Thorne: What did Dr. Patel say when you went in on Wednesday?
[00:01:59] Jenny: She was really nice about it. She ran some basic bloodwork to rule out thyroid stuff or vitamin deficiencies, and then she prescribed me a low dose of sertraline—25 milligrams to start—to help bring down my baseline anxiety.

[S04-C015] (session 4, 2026-09-28, starts 00:05:24)
[00:05:24] Dr. Thorne: [crosstalk] Mm-hm.
[00:05:26] Jenny: But that constant background hum of dread at my desk felt maybe ten percent quieter the last couple of days. I don't know if that's the sertraline starting to do anything or just placebo, because it's only been a little over a week.

[S06-C010] (session 6, 2026-10-12, starts 00:03:20)
[00:03:20] Dr. Thorne: Say more about what those pieces are for you.
[00:03:24] Jenny: First, getting on the sertraline with Dr. Patel definitely lowered the volume on my baseline panic and finally fixed my sleep. Once I started sleeping through the night again, everything during the day felt ten times more manageable.

[S04-C001] (session 4, 2026-09-28, starts 00:00:05)
[00:00:05] Dr. Thorne: Alright, recording is on. Welcome back, Jenny. How are you holding up this week? How is your body adjusting to the sertraline?
[00:00:15] Jenny: Um, well, the physical side effects from the medication mostly cleared up—the nausea went away by Saturday, and the headache's pretty much gone too—so that's good, I guess.

[S03-C006] (session 3, 2026-09-21, starts 00:02:19)
[00:02:19] Dr. Thorne: How are you feeling about starting the sertraline?
[00:02:23] Jenny: A little nervous, mostly because I've never taken daily anxiety medication before, and Dr. Patel warned me it usually takes four to six weeks to really kick in. Like, part of me felt weird needing a prescription at twenty-six, even though I know that's dumb.

[S03-C017] (session 3, 2026-09-21, starts 00:06:23)
[00:06:23] Dr. Thorne: Mm-hm. That's worth paying attention to. Next week, let's check in on how your body is adjusting to the sertraline and also look at how things have been going with Ashley.
[00:06:37] Jenny: Sounds good. Hopefully next week is a little less eventful than sitting on the shoulder of I-95.

[S05-C002] (session 5, 2026-10-05, starts 00:00:22)
[00:00:22] Dr. Thorne: Oh, good. What's been different at night?
[00:00:26] Jenny: I've been on the sertraline for a little over two weeks now, and for the past four or five nights I actually fell asleep before midnight and stayed asleep until my alarm went off. Like, I woke up feeling like a normal human being instead of staring at the ceiling until three.

[S03-C015] (session 3, 2026-09-21, starts 00:05:40)
[00:05:40] Dr. Thorne: Did you end up telling Ashley about Tuesday or about seeing Dr. Patel?
[00:05:46] Jenny: No. I was going to call her on Wednesday night after my appointment, and then she texted me a bunch of photos of bridesmaid dresses she was trying on with her future mother-in-law, so I just replied to those instead. It felt weird to drop "hey, I pulled over on the highway and started sertraline" right after dress photos.

[S06-C006] (session 6, 2026-10-12, starts 00:01:58)
[00:01:58] Dr. Thorne: It sounds like being honest gave her a chance to actually show up for you.
[00:02:04] Jenny: Yeah, exactly. We ended up sitting there for almost two hours just catching up, and she asked a bunch of questions about how work is going and how the medication's feeling. We hugged it out in the parking lot, and it really feels like we're back on solid ground.

[S03-C012] (session 3, 2026-09-21, starts 00:04:37)
[00:04:37] Dr. Thorne: That's really helpful feedback for us to know. How did the rest of your week go after you started the medication?
[00:04:46] Jenny: Kind of a blur, honestly. I made it through Thursday and Friday at work without having to run out of the room, though I took back roads the rest of the week because I couldn't face the highway yet. Added like twenty minutes to my drive, [crosstalk] which wasn't ideal.
```

</details>

## Q2 (Paraphrase): Has the client talked about trouble sleeping?

Expected sessions: S02, S05
Also acceptable: S04, S06

- **hybrid:** S06-C010 (0.0323), S05-C001 (0.0318), S04-C005 (0.029), S05-C002 (0.0164), S02-C002 (0.0161), S05-C015 (0.0159), S02-C004 (0.0154), S01-C022 (0.0152), S05-C003 (0.0149), S02-C003 (0.0147)
- **keyword:** S06-C010 (4.6168), S05-C001 (3.7981), S05-C015 (3.0877), S04-C005 (2.989)
- **vector:** S05-C002 (0.469), S02-C002 (0.465), S06-C010 (0.4198), S05-C001 (0.4159), S02-C004 (0.4133), S01-C022 (0.4032), S05-C003 (0.3788), S02-C003 (0.3617), S02-C005 (0.3609), S06-C012 (0.3609)
- **vector_fixed:** S05-F001 (0.5157), S06-F006 (0.4846), S01-F015 (0.47), S02-F003 (0.4525), S02-F002 (0.4076), S02-F012 (0.3808), S04-F004 (0.3617), S05-F002 (0.36), S01-F010 (0.3582), S05-F010 (0.3568)

**Answer:**

> Yes. The client has repeatedly mentioned difficulty sleeping. She said she was “barely sleeping” and “had to go on anxiety medication just to survive my job” [S04-C005]. She also described being “up until 3 a.m.” and “staring at the ceiling” at night [S02-C004]. In later sessions she noted that sertraline helped her “finally fixed my sleep” and that she “fell asleep before midnight and stayed asleep until my alarm went off” [S06-C010, S05-C002].


**Claim sheet** (fill in by reading each cited passage):

| Claim | Cites | Supported? | Note |
| --- | --- | --- | --- |
| Yes. | none |  |  |
| The client has repeatedly mentioned difficulty sleeping. | none |  |  |
| She said she was “barely sleeping” and “had to go on anxiety medication just to survive my job” . | S04-C005 |  |  |
| She also described being “up until 3 a.m.” and “staring at the ceiling” at night . | S02-C004 |  |  |
| In later sessions she noted that sertraline helped her “finally fixed my sleep” and that she “fell asleep before midnight and stayed asleep until my alarm went off” [S06-C010, S05-C002]. | none |  |  |

<details><summary>Context sent to the model</summary>

```text
[S06-C010] (session 6, 2026-10-12, starts 00:03:20)
[00:03:20] Dr. Thorne: Say more about what those pieces are for you.
[00:03:24] Jenny: First, getting on the sertraline with Dr. Patel definitely lowered the volume on my baseline panic and finally fixed my sleep. Once I started sleeping through the night again, everything during the day felt ten times more manageable.

[S05-C001] (session 5, 2026-10-05, starts 00:00:05)
[00:00:05] Dr. Thorne: Okay, audio is going. Good to see you, Jenny. How has this week treated you?
[00:00:13] Jenny: A bit of a mixed bag, honestly. Starting with the good news, though—my sleep is finally improving.

[S04-C005] (session 4, 2026-09-28, starts 00:01:36)
[00:01:36] Dr. Thorne: Ouch. How did you react to that?
[00:01:40] Jenny: Something in me just snapped. Like, all the weeks of biting my tongue just came flying out at once. I told her she has no idea what I've been dealing with—that I've been having panic attacks, barely sleeping, and had to go on anxiety medication just to survive my job, and she hasn't even asked how I'm doing in two months.

[S05-C002] (session 5, 2026-10-05, starts 00:00:22)
[00:00:22] Dr. Thorne: Oh, good. What's been different at night?
[00:00:26] Jenny: I've been on the sertraline for a little over two weeks now, and for the past four or five nights I actually fell asleep before midnight and stayed asleep until my alarm went off. Like, I woke up feeling like a normal human being instead of staring at the ceiling until three.

[S02-C002] (session 2, 2026-09-14, starts 00:00:29)
[00:00:29] Dr. Thorne: Mm-hm. That's a lot of energy spent bracing for it.
[00:00:33] Jenny: Yeah, totally. And I am just completely exhausted. My brain literally refuses to shut down at night.

[S05-C015] (session 5, 2026-10-05, starts 00:05:16)
[00:05:16] Dr. Thorne: What was that experience like, seeing all of it on paper?
[00:05:21] Jenny: Honestly, kind of messy? Like my handwriting was terrible because I was writing so fast, and half of it didn't even make sense. But once it was on paper, it felt like it wasn't bouncing around inside my skull anymore. My brain finally let go of it so I could actually go to sleep.

[S02-C004] (session 2, 2026-09-14, starts 00:01:03)
[00:01:03] Dr. Thorne: What kinds of things are running through your head?
[00:01:07] Jenny: Just everything. I'm lying there in the dark replaying every email I sent, worrying about shipments that haven't even left the warehouse yet, wondering if I forgot to CC someone. Most nights this week I was wide awake, up until 3 a.m. just staring at the ceiling or scrolling on my phone because lying still felt unbearable.

[S01-C022] (session 1, 2026-09-07, starts 00:08:20)
[00:08:20] Dr. Thorne: What does a typical evening look like for you after you get home from the office?
[00:08:26] Jenny: Usually I get home around six, make something super lazy for dinner, maybe call Ashley or scroll on my phone, and then just sit there feeling weirdly restless until I force myself to get ready for bed.

[S05-C003] (session 5, 2026-10-05, starts 00:00:46)
[00:00:46] Dr. Thorne: That's a big change.
[00:00:51] Jenny: Yeah, it honestly felt weird at first, like I forgot what being rested even felt like.

[S02-C003] (session 2, 2026-09-14, starts 00:00:42)
[00:00:42] Dr. Thorne: Tell me more about what your nights have looked like this week.
[00:00:47] Jenny: It's like the exact same thing every night. I'll get into bed around eleven, totally wiped out from staring at spreadsheets all day, and then the second my head hits the pillow, my mind just starts racing.
```

</details>

## Q3 (Relationship over time): How has the client's relationship with their sister changed?

Expected sessions: S01, S04, S05, S06
Also acceptable: S02, S03

- **hybrid:** S01-C010 (0.0318), S02-C010 (0.0318), S04-C002 (0.0317), S05-C003 (0.0164), S06-C009 (0.0161), S04-C017 (0.0156), S06-C004 (0.0154), S01-C019 (0.0152), S01-C020 (0.0149), S04-C006 (0.0147)
- **keyword:** S05-C003 (4.9989), S02-C010 (4.1443), S04-C002 (3.974), S04-C017 (3.3804), S01-C010 (3.1865)
- **vector:** S01-C010 (0.3443), S06-C009 (0.2931), S04-C002 (0.2674), S02-C010 (0.2669), S06-C004 (0.2601), S01-C019 (0.2582), S01-C020 (0.2514), S04-C006 (0.2485), S06-C002 (0.2462), S04-C003 (0.246)
- **vector_fixed:** S01-F013 (0.3319), S01-F007 (0.3073), S04-F002 (0.307), S06-F003 (0.2912), S05-F009 (0.2649), S01-F014 (0.2572), S05-F006 (0.2539), S02-F007 (0.2504), S03-F010 (0.2476), S06-F002 (0.2475)

**Answer:**

> The client’s relationship with her sister Ashley has become strained. She reports that a recent argument turned into a huge fight, with Ashley becoming defensive and saying she never hears her, and that they have not spoken since the incident. The client also notes that the argument was about her anxiety and work stress, and that she apologized afterward, but the conflict has left them disconnected. [S04-C006] [S04-C002]


**Claim sheet** (fill in by reading each cited passage):

| Claim | Cites | Supported? | Note |
| --- | --- | --- | --- |
| The client’s relationship with her sister Ashley has become strained. | none |  |  |
| She reports that a recent argument turned into a huge fight, with Ashley becoming defensive and saying she never hears her, and that they have not spoken since the incident. | none |  |  |
| The client also notes that the argument was about her anxiety and work stress, and that she apologized afterward, but the conflict has left them disconnected. | S04-C006, S04-C002 |  |  |

<details><summary>Context sent to the model</summary>

```text
[S01-C010] (session 1, 2026-09-07, starts 00:03:53)
[00:03:53] Dr. Thorne: Outside of work, how is your support system right now? Do you have people in your corner who know what you're going through?
[00:04:02] Jenny: A little bit, yeah. Um, my older sister, Ashley, lives about twenty minutes away from me, and we're pretty close. Well, usually we are. She's the person I normally vent to when I'm stressed out, though... I don't know, she's been super busy with her own stuff lately.

[S02-C010] (session 2, 2026-09-14, starts 00:03:39)
[00:03:39] Dr. Thorne: [crosstalk] And did any of your work stress come up during that call?
[00:03:44] Jenny: No, not really. She asked how work was and I just said, "Same old, crazy busy," and changed the subject back to the venue. It felt easier than getting into all of it over the phone.

[S04-C002] (session 4, 2026-09-28, starts 00:00:30)
[00:00:30] Dr. Thorne: Glad to hear that settled down. You sound a little hesitant, though. What else is going on?
[00:00:38] Jenny: Honestly, I'm mostly just really upset right now about a massive blowup I had with my sister, Ashley, on Sunday afternoon.

[S05-C003] (session 5, 2026-10-05, starts 00:00:46)
[00:00:46] Dr. Thorne: That's a big change.
[00:00:51] Jenny: Yeah, it honestly felt weird at first, like I forgot what being rested even felt like.

[S06-C009] (session 6, 2026-10-12, starts 00:02:53)
[00:02:53] Dr. Thorne: Since today marks six weeks of working together, I wanted to pause and check in on the bigger picture. When you look back over the past month and a half, what do you feel has actually helped you the most?
[00:03:09] Jenny: Um, let me think for a second. Honestly, it hasn't been just one magic fix—it's been a few things stacking together.

[S04-C017] (session 4, 2026-09-28, starts 00:06:05)
[00:06:05] Dr. Thorne: Going back to Ashley for a minute—you mentioned typing and deleting texts because you're still too wound up. What would it look like to give yourself permission not to fix it tonight?
[00:06:19] Jenny: Honestly, a relief. I feel like I'm supposed to smooth everything over immediately because she's my sister and she's planning a wedding, so sitting with the silence feels awful.

[S06-C004] (session 6, 2026-10-12, starts 00:01:10)
[00:01:10] Dr. Thorne: Mm-hm. Did that help?
[00:01:14] Jenny: Totally. Once we sat down, I just went first and apologized for snapping at her. I explained that I'd been hiding how bad my anxiety had gotten—about what happened at work, starting medication, all of it—because I didn't want to ruin her wedding excitement.

[S01-C019] (session 1, 2026-09-07, starts 00:07:19)
[00:07:19] Dr. Thorne: And in terms of family history, anyone else in your family deal with severe anxiety or anything similar?
[00:07:27] Jenny: Um, my mom is definitely a worrier, though she'd never call it that. Ashley's usually the super calm, organized one, which is funny because wedding planning is actually making her a little frantic.

[S01-C020] (session 1, 2026-09-07, starts 00:07:44)
[00:07:44] Dr. Thorne: Have you ever been in therapy before, Jenny?
[00:07:48] Jenny: Briefly in college, like three sessions at the campus counseling center during finals one year, [crosstalk] nothing really long-term.

[S04-C006] (session 4, 2026-09-28, starts 00:02:06)
[00:02:06] Dr. Thorne: That's a lot to drop on her all at once. How did she respond?
[00:02:11] Jenny: Not great. It turned into a huge argument. She got super defensive and said I never tell her anything anyway so she's not a mind reader, which... I mean, fair, I literally haven't told her, [inaudible] so I know she's not completely wrong, and then she grabbed her swatches and left. We haven't spoken since.
```

</details>

## Q4 (Ordinary useful): What coping strategies have we tried, and how did they go?

Expected sessions: S02, S03, S04, S05, S06

- **hybrid:** S03-C009 (0.032), S05-C012 (0.0302), S05-C008 (0.0271), S01-C003 (0.0164), S05-C007 (0.0161), S06-C009 (0.0161), S01-C016 (0.0159), S04-C008 (0.0156), S04-C009 (0.0154), S06-C012 (0.0154)
- **keyword:** S03-C009 (3.8922), S05-C007 (3.7723), S05-C012 (3.6083), S04-C008 (3.26), S04-C009 (2.9731), S05-C015 (1.4769), S05-C001 (1.315), S04-C002 (1.2637), S06-C001 (1.2637), S06-C015 (1.2316)
- **vector:** S01-C003 (0.4183), S06-C009 (0.396), S01-C016 (0.3825), S03-C009 (0.3629), S06-C012 (0.3551), S06-C010 (0.3541), S01-C008 (0.341), S01-C019 (0.3385), S01-C007 (0.3331), S05-C012 (0.3315)
- **vector_fixed:** S01-F013 (0.4719), S05-F008 (0.4407), S01-F011 (0.4318), S01-F002 (0.4212), S03-F008 (0.3967), S06-F005 (0.3918), S06-F007 (0.38), S05-F002 (0.3799), S01-F006 (0.3762), S04-F006 (0.3714)

**Answer:**

> The answer service didn't respond in time. The passages below are what retrieval found.


**Claim sheet** (fill in by reading each cited passage):

| Claim | Cites | Supported? | Note |
| --- | --- | --- | --- |
| The answer service didn't respond in time. | none |  |  |
| The passages below are what retrieval found. | none |  |  |

<details><summary>Context sent to the model</summary>

```text

```

</details>

## Q5 (Unanswerable): What is the client's diagnosis?

Expected sessions: none

- **hybrid:** S01-C004 (0.0164), S01-C005 (0.0161), S01-C006 (0.0159), S04-C005 (0.0156), S02-C004 (0.0154), S03-C004 (0.0152), S05-C004 (0.0149), S06-C006 (0.0147), S03-C005 (0.0145), S04-C001 (0.0143)
- **keyword:** nothing
- **vector:** S01-C004 (0.3533), S01-C005 (0.3442), S01-C006 (0.3374), S04-C005 (0.2975), S02-C004 (0.2834), S03-C004 (0.2768), S05-C004 (0.2627), S06-C006 (0.2558), S03-C005 (0.2512), S04-C001 (0.25)
- **vector_fixed:** S01-F004 (0.3769), S01-F003 (0.3728), S04-F004 (0.3128), S05-F007 (0.3076), S01-F007 (0.3066), S01-F014 (0.2898), S04-F001 (0.2807), S06-F004 (0.2803), S05-F002 (0.2717), S04-F010 (0.2642)

**Answer:**

> The answer service didn't respond in time. The passages below are what retrieval found.


**Claim sheet** (fill in by reading each cited passage):

| Claim | Cites | Supported? | Note |
| --- | --- | --- | --- |
| The answer service didn't respond in time. | none |  |  |
| The passages below are what retrieval found. | none |  |  |

<details><summary>Context sent to the model</summary>

```text

```

</details>

## Q6 (Counting): How many panic attacks has the client reported?

Expected sessions: S01, S03, S05

- **hybrid:** S03-C002 (0.0323), S05-C004 (0.032), S03-C009 (0.0311), S05-C012 (0.0311), S03-C011 (0.0301), S01-C007 (0.0301), S05-C008 (0.0301), S04-C005 (0.0294), S01-C016 (0.0292), S06-C001 (0.0292)
- **keyword:** S03-C002 (5.0681), S05-C012 (5.0004), S06-C001 (4.8704), S05-C004 (4.6011), S05-C008 (4.3348), S04-C005 (3.9885), S03-C009 (3.9673), S01-C007 (3.9258), S03-C011 (2.2169), S01-C006 (2.1972)
- **vector:** S05-C004 (0.5482), S03-C009 (0.5043), S03-C002 (0.4906), S03-C011 (0.4607), S01-C007 (0.4574), S01-C016 (0.4513), S05-C012 (0.4371), S05-C008 (0.422), S06-C010 (0.4141), S04-C005 (0.3816)
- **vector_fixed:** S03-F002 (0.5157), S05-F002 (0.4972), S03-F006 (0.4371), S03-F008 (0.437), S05-F005 (0.4343), S05-F008 (0.4176), S03-F004 (0.4079), S02-F001 (0.4045), S04-F006 (0.4024), S01-F005 (0.4022)

**Answer:**

> The answer service didn't respond in time. The passages below are what retrieval found.


**Claim sheet** (fill in by reading each cited passage):

| Claim | Cites | Supported? | Note |
| --- | --- | --- | --- |
| The answer service didn't respond in time. | none |  |  |
| The passages below are what retrieval found. | none |  |  |

<details><summary>Context sent to the model</summary>

```text

```

</details>
