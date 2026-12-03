# Chat-first redesign: decisions, Dec 3, 2026

This note records why Throughline is moving from a website with an ask page to a chat, which routes I considered, and what I decided before any code changed. The screens as they looked before the change are in [the before note](../2026-12-03-before-chat-first/README.md).

## The feedback

When the professor reviewed Throughline on Dec 3, he said it should be chat first, closer to Discord than to a website. A therapist should open it, send a message and have it work out what they want, and it should feel like something you could use on a phone. Because the landing page and the role pages put a website in front of the chat, they weren't what he was looking for. He also said the earlier assignment templates were examples, not requirements, so the demo is graded on how well I design the experience instead of on matching a checklist.

## Two routes

I mocked up two ways to make the app chat first on a phone before choosing one.

![Phone web chat compared with a Discord bot](route-options-phone.webp)

The first route keeps Throughline on my own server as a web chat that can be installed to a phone's home screen, so it opens like an app without browser bars. The second is a real Discord bot, where a therapist links their Discord account once and then asks questions in a direct message. I chose the web chat, and the professor confirmed he didn't want a bot. Since the transcripts stand in for clinical records, sending every question and passage through Discord's servers would be hard to defend, while the web chat keeps the data behind the login I already tested and needs no setup outside my server.

## What I decided

**Each visit starts a fresh chat.** One long conversation felt cluttered, so the app opens to a new chat with a "New chat" button, and past chats move into a menu where they can be reopened.

**Evidence appears on request.** Showing every retrieved passage under each answer, as the old ask page did, made the screen hard to read. Each claim now carries a small citation chip, and clicking one opens that passage with the lines around it, in a side panel on desktop and a sheet that slides up on a phone. Because an answer can cite several passages, a "Sources" button under it lists each one it used.

**Follow-up questions stay in the chat.** A question like "Did it help right away?" uses the earlier turns to work out what "it" means, then searches the transcripts again, so the new answer cites its own passages.

**A client switcher sits at the top.** Each chat belongs to one client. Tapping the client's name opens a client card with a session-by-session timeline, built from the one-line notes I wrote for each session, along with the people she has talked about. I chose those notes over an AI-written summary because they are accurate and add no new place where the model could be wrong.

**Permissions stay in Settings.** Access control still matters for client records, but it doesn't belong on the main screen, which is also how my Fiserv project handled it.

**Desktop and phone are designed together.** The demo will likely be shown on a laptop or projector, so the desktop layout matters as much as the phone one.

**People stay signed in.** Opening the chat with no account at all would make the fictional client's records public and let anyone run up model costs. Instead, a therapist signs in once on a device and the app opens straight to the chat after that; classmates keep using the demo account I share privately.

![Phone screens: fresh chat, answer, source sheet, past chats](chat-phone-v2.webp)

![Desktop: a fresh chat, then an answer with its source open](chat-desktop-v2.webp)

![Desktop: a follow-up question with its own sources](chat-desktop-followup.webp)

## Build order

If time runs short before the Dec 7 deploy, features ship in this order: a cited answer with the source panel, then new chat and past chats, then the client switcher and card, then dropping a transcript into the chat. Polishing how the chat feels comes before adding more features.

## Help received

Claude, an AI coding assistant, made the mockups from my direction, wrote up the two routes for me to compare and drafted this note from my decisions. The professor's feedback set the direction.
