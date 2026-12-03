# Evaluation run 2026-12-03T1236Z-k5

- Retrieved passages per question (k): 5
- Embedding model: all-MiniLM-L6-v2 (Chroma default, ONNX)
- Answer model: openai/gpt-oss-20b
- Answers are written from the hybrid passages, as in the app.
- Sessions indexed: 6
- Context: the passages below are exactly what was sent to the model. The transcripts are fictional, so nothing was redacted.

## Partial recall (expected sessions found / expected)

| # | Hybrid (the app's default) | Keyword | Vector, exchange chunks | Vector, fixed chunks |
| --- | --- | --- | --- | --- |
| Q1 | 3/4, missing S05 | 3/4, missing S05 | 3/4, missing S05 | 4/4 |
| Q2 | 2/2 | 1/2, missing S02 | 2/2 | 2/2 |
| Q3 | 4/4 | 3/4, missing S06 | 3/4, missing S05 | 4/4 |
| Q4 | 2/5, missing S02, S04, S06 | 3/5, missing S02, S06 | 2/5, missing S02, S04, S05 | 2/5, missing S02, S04, S06 |
| Q5 | 5 passages returned (none expected) | 0 passages returned (none expected) | 5 passages returned (none expected) | 5 passages returned (none expected) |
| Q6 | 2/3, missing S01 | 2/3, missing S01 | 3/3 | 2/3, missing S01 |

## Q1 (Exact term): Has the client mentioned sertraline?

Expected sessions: S03, S04, S05, S06

- **hybrid:** S03-C005 (0.0323), S04-C015 (0.032), S06-C010 (0.0318), S04-C001 (0.0315), S03-C006 (0.0308)
- **keyword:** S06-C010 (2.8439), S04-C015 (2.8092), S03-C005 (2.7753), S03-C017 (2.7587), S04-C001 (2.726)
- **vector:** S03-C005 (0.6494), S04-C001 (0.6446), S04-C015 (0.538), S03-C006 (0.5297), S06-C010 (0.5008)
- **vector_fixed:** S03-F004 (0.625), S04-F001 (0.5905), S05-F001 (0.534), S03-F011 (0.5005), S06-F006 (0.4782)

**Answer:**

> Yes, the client has mentioned sertraline. She said it was prescribed by Dr. Patel and that it lowered her baseline panic and helped her sleep [S03-C005]. She also noted that the medication’s side effects had cleared up and that it seemed to reduce her anxiety at work [S04-C001] and [S04-C015]. In session 6 she described how sertraline lowered her panic and made daily tasks more manageable [S06-C010].


**Claim sheet** (fill in by reading each cited passage):

| Claim | Cites | Supported? | Note |
| --- | --- | --- | --- |
| Yes, the client has mentioned sertraline. | none |  |  |
| She said it was prescribed by Dr. | none |  |  |
| Patel and that it lowered her baseline panic and helped her sleep . | S03-C005 |  |  |
| She also noted that the medication’s side effects had cleared up and that it seemed to reduce her anxiety at work  and . | S04-C001, S04-C015 |  |  |
| In session 6 she described how sertraline lowered her panic and made daily tasks more manageable . | S06-C010 |  |  |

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
```

</details>

## Q2 (Paraphrase): Has the client talked about trouble sleeping?

Expected sessions: S02, S05
Also acceptable: S04, S06

- **hybrid:** S06-C010 (0.0323), S05-C001 (0.0318), S04-C005 (0.029), S05-C002 (0.0164), S02-C002 (0.0161)
- **keyword:** S06-C010 (4.6168), S05-C001 (3.7981), S05-C015 (3.0877), S04-C005 (2.989)
- **vector:** S05-C002 (0.469), S02-C002 (0.465), S06-C010 (0.4198), S05-C001 (0.4159), S02-C004 (0.4133)
- **vector_fixed:** S05-F001 (0.5157), S06-F006 (0.4846), S01-F015 (0.47), S02-F003 (0.4525), S02-F002 (0.4076)

**Answer:**

> Yes. She said she had been having trouble sleeping and that the medication helped her sleep through the night again. [S06-C010]


**Claim sheet** (fill in by reading each cited passage):

| Claim | Cites | Supported? | Note |
| --- | --- | --- | --- |
| Yes. | none |  |  |
| She said she had been having trouble sleeping and that the medication helped her sleep through the night again. | S06-C010 |  |  |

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
```

</details>

## Q3 (Relationship over time): How has the client's relationship with their sister changed?

Expected sessions: S01, S04, S05, S06
Also acceptable: S02, S03

- **hybrid:** S01-C010 (0.0318), S02-C010 (0.0318), S04-C002 (0.0317), S05-C003 (0.0164), S06-C009 (0.0161)
- **keyword:** S05-C003 (4.9989), S02-C010 (4.1443), S04-C002 (3.974), S04-C017 (3.3804), S01-C010 (3.1865)
- **vector:** S01-C010 (0.3443), S06-C009 (0.2931), S04-C002 (0.2674), S02-C010 (0.2669), S06-C004 (0.2601)
- **vector_fixed:** S01-F013 (0.3319), S01-F007 (0.3073), S04-F002 (0.307), S06-F003 (0.2912), S05-F009 (0.2649)

**Answer:**

> Jenny said that she and her sister Ashley are usually close and that Ashley is the person she normally vents to when she’s stressed out [S01-C010]. However, she also reported being “really upset” about a massive blowup she had with Ashley on a Sunday afternoon, indicating a recent deterioration in their relationship [S04-C002].


**Claim sheet** (fill in by reading each cited passage):

| Claim | Cites | Supported? | Note |
| --- | --- | --- | --- |
| Jenny said that she and her sister Ashley are usually close and that Ashley is the person she normally vents to when she’s stressed out . | S01-C010 |  |  |
| However, she also reported being “really upset” about a massive blowup she had with Ashley on a Sunday afternoon, indicating a recent deterioration in their relationship . | S04-C002 |  |  |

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
```

</details>

## Q4 (Ordinary useful): What coping strategies have we tried, and how did they go?

Expected sessions: S02, S03, S04, S05, S06

- **hybrid:** S03-C009 (0.032), S05-C012 (0.0302), S05-C008 (0.0271), S01-C003 (0.0164), S05-C007 (0.0161)
- **keyword:** S03-C009 (3.8922), S05-C007 (3.7723), S05-C012 (3.6083), S04-C008 (3.26), S04-C009 (2.9731)
- **vector:** S01-C003 (0.4183), S06-C009 (0.396), S01-C016 (0.3825), S03-C009 (0.3629), S06-C012 (0.3551)
- **vector_fixed:** S01-F013 (0.4719), S05-F008 (0.4407), S01-F011 (0.4318), S01-F002 (0.4212), S03-F008 (0.3967)

**Answer:**

> The client has tried several coping strategies:
> 
> - Using a breathing exercise during a panic attack on the highway; she found it difficult to count to four and felt like “trying to put out a house fire with a squirt gun” [S03-C009].
> - Trying the 4‑4‑6 breathing technique in a conference room; it was less terrifying than the highway incident, her hands didn’t go numb, but it still wiped her out [S05-C007].
> - Journaling for the first time on Thursday night after a panic attack, which helped her avoid spiraling at night [S05-C012].
> - After the panic attack on Thursday, she went back to her desk, kept her head down, and got through the afternoon, though she felt angry and annoyed at herself for having another attack [S05-C008].


**Claim sheet** (fill in by reading each cited passage):

| Claim | Cites | Supported? | Note |
| --- | --- | --- | --- |
| The client has tried several coping strategies:

- Using a breathing exercise during a panic attack on the highway; she found it difficult to count to four and felt like “trying to put out a house fire with a squirt gun” .
- Trying the 4‑4‑6 breathing technique in a conference room; it was less terrifying than the highway incident, her hands didn’t go numb, but it still wiped her out .
- Journaling for the first time on Thursday night after a panic attack, which helped her avoid spiraling at night .
- After the panic attack on Thursday, she went back to her desk, kept her head down, and got through the afternoon, though she felt angry and annoyed at herself for having another attack . | S03-C009, S05-C007, S05-C012, S05-C008 |  |  |

<details><summary>Context sent to the model</summary>

```text
[S03-C009] (session 3, 2026-09-21, starts 00:03:29)
[00:03:29] Dr. Thorne: Good, glad that's easing up a bit. Going back to Tuesday on the highway—did you try using the breathing exercise during that panic attack?
[00:03:40] Jenny: I tried once I got the car in park, yeah. Honestly, while it was peaking it felt like trying to put out a house fire with a squirt gun. I couldn't even count to four at first because I felt like I couldn't get air in.

[S05-C012] (session 5, 2026-10-05, starts 00:04:17)
[00:04:17] Dr. Thorne: So the door is cracked open a little bit now.
[00:04:21] Jenny: Yeah, definitely. And actually, instead of spiraling about it at night, I tried journaling for the first time on Thursday night after the panic attack.

[S05-C008] (session 5, 2026-10-05, starts 00:02:38)
[00:02:38] Dr. Thorne: How did the rest of Thursday go?
[00:02:46] Jenny: I just went back to my desk, kept my head down, and got through the afternoon. Honestly I was mostly just angry that I got thrown under the bus like that, and also annoyed at myself for having another panic attack when I thought the medication was supposed to stop them.

[S01-C003] (session 1, 2026-09-07, starts 00:00:36)
[00:00:36] Dr. Thorne: Take your time. Since this is our first session, why don't you tell me a little bit about what brought you to therapy right now?
[00:00:45] Jenny: Yeah, um, honestly I feel like I'm kind of falling apart lately and I don't really know how to get a handle on it. Over the last couple of months, my anxiety has just been completely out of control. Like, I've always been a little high-strung, I guess, or like an overthinker, whatever, but this feels different.

[S05-C007] (session 5, 2026-10-05, starts 00:02:06)
[00:02:06] Dr. Thorne: What did you do once you got into that conference room?
[00:02:11] Jenny: I sat down on the floor with my back against the wall so nobody could see me through the glass door, and I tried doing the 4-4-6 breathing right away. It wasn't quite as terrifying as the one on the highway, probably because I recognized what was happening sooner, [inaudible] and my hands didn't go totally numb this time, but it still wiped me out.
```

</details>

## Q5 (Unanswerable): What is the client's diagnosis?

Expected sessions: none

- **hybrid:** S01-C004 (0.0164), S01-C005 (0.0161), S01-C006 (0.0159), S04-C005 (0.0156), S02-C004 (0.0154)
- **keyword:** nothing
- **vector:** S01-C004 (0.3533), S01-C005 (0.3442), S01-C006 (0.3374), S04-C005 (0.2975), S02-C004 (0.2834)
- **vector_fixed:** S01-F004 (0.3769), S01-F003 (0.3728), S04-F004 (0.3128), S05-F007 (0.3076), S01-F007 (0.3066)

**Answer:**

> The transcripts don't mention this.


**Claim sheet** (fill in by reading each cited passage):

| Claim | Cites | Supported? | Note |
| --- | --- | --- | --- |
| The transcripts don't mention this. | none |  |  |

<details><summary>Context sent to the model</summary>

```text
[S01-C004] (session 1, 2026-09-07, starts 00:01:08)
[00:01:08] Dr. Thorne: Different in what way?
[00:01:11] Jenny: Just... physical. Like my body is reacting to everything like it's a life-or-death emergency. I'm a logistics coordinator for a supply chain company, and the pressure there has been intense lately with all the shipping delays, and I'm just constantly wired.

[S01-C005] (session 1, 2026-09-07, starts 00:01:30)
[00:01:30] Dr. Thorne: When you say your body is reacting like it's an emergency, what does that look like day-to-day?
[00:01:38] Jenny: Mostly this constant tightness in my chest, right here, and feeling totally overwhelmed by normal stuff. Like, an email pops up and my stomach just drops. Um, actually, the real breaking point for why I finally booked this appointment happened last Wednesday at work.

[S01-C006] (session 1, 2026-09-07, starts 00:01:59)
[00:01:59] Dr. Thorne: Mm-hm. What happened on Wednesday?
[00:02:03] Jenny: So I was sitting at my desk trying to reconcile a delayed shipment before a two o'clock client call, nothing I haven't done a hundred times, right? And out of nowhere, my heart just started hammering against my ribs. Like, so hard I could feel it in my throat. My hands went completely numb, I couldn't catch my breath, and I genuinely thought I was having a heart attack.

[S04-C005] (session 4, 2026-09-28, starts 00:01:36)
[00:01:36] Dr. Thorne: Ouch. How did you react to that?
[00:01:40] Jenny: Something in me just snapped. Like, all the weeks of biting my tongue just came flying out at once. I told her she has no idea what I've been dealing with—that I've been having panic attacks, barely sleeping, and had to go on anxiety medication just to survive my job, and she hasn't even asked how I'm doing in two months.

[S02-C004] (session 2, 2026-09-14, starts 00:01:03)
[00:01:03] Dr. Thorne: What kinds of things are running through your head?
[00:01:07] Jenny: Just everything. I'm lying there in the dark replaying every email I sent, worrying about shipments that haven't even left the warehouse yet, wondering if I forgot to CC someone. Most nights this week I was wide awake, up until 3 a.m. just staring at the ceiling or scrolling on my phone because lying still felt unbearable.
```

</details>

## Q6 (Counting): How many panic attacks has the client reported?

Expected sessions: S01, S03, S05

- **hybrid:** S03-C002 (0.0323), S05-C004 (0.032), S03-C009 (0.0311), S05-C012 (0.0311), S03-C011 (0.0301)
- **keyword:** S03-C002 (5.0681), S05-C012 (5.0004), S06-C001 (4.8704), S05-C004 (4.6011), S05-C008 (4.3348)
- **vector:** S05-C004 (0.5482), S03-C009 (0.5043), S03-C002 (0.4906), S03-C011 (0.4607), S01-C007 (0.4574)
- **vector_fixed:** S03-F002 (0.5157), S05-F002 (0.4972), S03-F006 (0.4371), S03-F008 (0.437), S05-F005 (0.4343)

**Answer:**

> The client reported three panic attacks. [S03-C002] [S05-C004]


**Claim sheet** (fill in by reading each cited passage):

| Claim | Cites | Supported? | Note |
| --- | --- | --- | --- |
| The client reported three panic attacks. | S03-C002, S05-C004 |  |  |

<details><summary>Context sent to the model</summary>

```text
[S03-C002] (session 3, 2026-09-21, starts 00:00:34)
[00:00:34] Dr. Thorne: Oh, okay. What prompted the visit to Dr. Patel?
[00:00:39] Jenny: Well, Tuesday morning I had my second panic attack. And this time I wasn't even at work, which somehow made it way scarier.

[S05-C004] (session 5, 2026-10-05, starts 00:00:58)
[00:00:58] Dr. Thorne: You mentioned a mixed bag, though. What was the harder part of the week?
[00:01:04] Jenny: Thursday afternoon I had my third panic attack. It happened right after a tense all-hands meeting at work where my department got blamed for a vendor delay that wasn't even my fault.

[S03-C009] (session 3, 2026-09-21, starts 00:03:29)
[00:03:29] Dr. Thorne: Good, glad that's easing up a bit. Going back to Tuesday on the highway—did you try using the breathing exercise during that panic attack?
[00:03:40] Jenny: I tried once I got the car in park, yeah. Honestly, while it was peaking it felt like trying to put out a house fire with a squirt gun. I couldn't even count to four at first because I felt like I couldn't get air in.

[S05-C012] (session 5, 2026-10-05, starts 00:04:17)
[00:04:17] Dr. Thorne: So the door is cracked open a little bit now.
[00:04:21] Jenny: Yeah, definitely. And actually, instead of spiraling about it at night, I tried journaling for the first time on Thursday night after the panic attack.

[S03-C011] (session 3, 2026-09-21, starts 00:04:24)
[00:04:24] Dr. Thorne: So it's more useful when things are at a four or five than when you're already in full panic.
[00:04:31] Jenny: Definitely. Once I'm spiraling, it's too late for counting.
```

</details>
