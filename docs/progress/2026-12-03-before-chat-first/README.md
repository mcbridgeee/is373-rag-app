# Before the chat-first change, Dec 3, 2026

This records how Throughline looked before the chat-first redesign, so the change can be compared later.

## Why it's changing

On Dec 3 the professor reviewed Throughline and said it should be chat first, closer to Discord than a website. A therapist should open it, send a message, and have it work out what they want, whether that's an answer, an import or the people list. It should work on a phone and could take images. The landing page and the role pages were not what he was looking for. The existing pages stay, but they move behind a settings or account area, and the chat becomes the first screen after login.

## What it looked like

The screenshots come from a local run of `main` at commit `6d65c13`, the same code that is hosted. The local run had no model key, so the answer screenshot (3) comes from the hosted public sample answer instead, captured the same day. Desktop images are 1440 px wide, scaled down. Phone images are an iPhone 13 viewport.

| Screen | Desktop | Phone |
| --- | --- | --- |
| 1. Landing (signed out) | [desktop](1-landing-desktop.webp) | [phone](1-landing-phone.webp) |
| 2. Login | [desktop](2-login-desktop.webp) | [phone](2-login-phone.webp) |
| 3. Public sample answer (hosted) | [desktop](3-public-demo-hosted.webp) | |
| 4. Home after login | [desktop](4-home-desktop.webp) | [phone](4-home-phone.webp) |
| 5. Ask | [desktop](5-ask-desktop.webp) | [phone](5-ask-phone.webp) |
| 6. Sessions | [desktop](6-sessions-desktop.webp) | [phone](6-sessions-phone.webp) |
| 7. People list | [desktop](7-people-desktop.webp) | [phone](7-people-phone.webp) |
| 8. Account | [desktop](8-account-desktop.webp) | [phone](8-account-phone.webp) |

## What I noticed

- After login, the first screen (4) is still the marketing landing page with a signed-in menu. Asking a question takes another click, and then a form with three search options.
- On a phone, the ask form puts the client details and search settings before the question box.
- Every screen except the answer is a page to read, not a conversation.

The route I chose and why are in [the decision note](../2026-12-03-chat-first-decision/README.md). After screenshots will be added once the change is live.
