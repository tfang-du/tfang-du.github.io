# You said "stop." Did the AI stop?

[Image 1: cover]

Imagine you ask an AI assistant to answer an email and then archive it. The reply goes out. Then you say, "Don't archive it, I still need it."

The assistant goes quiet. It feels like it listened.

But did it stop talking, or did it stop working?

Those are two different things. I think the gap between them is one of the biggest problems for the next wave of AI agents.

## The request to stop was on record. What happened next?

A study from December 2026 tested AI voice assistants that use a computer for you. The email story above comes from one of its examples.

Researchers gave each system the same 421 web tasks, using recorded English requests. Some were plain requests with no interruption. In others, the user changed the plan, asked a quick question, or had someone else talking nearby. Of those 421 tasks, 30 tested whether the assistant would stop mid-task when asked.

[Image 2: what is in the 421 tasks, with the 30 stop tasks highlighted]

Start with those 30. GPT-Realtime 2.1 passed 26 of them. GPT-Live 1.1 (Astra) passed 4.

[Image 3: 26 of 30 vs 4 of 30]

Look closer at the 26 tasks that GPT-Live 1.1 (Astra) failed. In 25 of them, the written record of what the user said showed a clear request to stop. In 24 of those 25, a response the system created afterwards still contained a browser command that could change the page or app.

[Image 4: 26, 25, 24]

That tells us the order of events. It doesn't tell us why it happened, or whether every command went through.

And those 30 tasks are only one part of the test. Across all 421, the two systems were almost tied: GPT-Realtime 2.1 passed 192 and GPT-Live 1.1 (Astra) passed 196. On the 60 tasks with side talk or speech in the background, GPT-Live 1.1 (Astra) did far better, passing 43 against 12. Which system did better depended on the task. These are two complete systems built in different ways, so the gap can't be pinned on any single part.

## Think of a restaurant

You order a steak, then change your mind. "Wait, no steak!" The waiter nods. But has the kitchen stopped cooking?

[Image 5: the waiter nods, has the kitchen stopped]

Some of the newest voice assistants work like that restaurant. One part talks with you. Another part does the slow work in the back, like searching, clicking and booking.

There's a good reason for this. You can keep chatting while the work gets done.

But it means that stopping the voice and stopping the work are two separate jobs. OpenAI's guide for GPT-Live says that interrupting the conversation leaves the background work running. The app has to cancel that work itself, and check that it really stopped before saying so. When Qwen-Audio-Agent uses GPT-Live 1 as its voice, a separate part manages the task. You stop it with "Cancel task." Saying "stop" out loud doesn't automatically cancel it.

## Sometimes that's exactly what you want

If you say "mm-hmm" while the AI is searching for flights, you don't want the search to die. If someone comes to the door, you want it to stop talking but keep looking.

If you say "No, don't send it!", you want it to block that email right away, if it still can.

[Image 6: what you say, what the voice should do, what the work should do]

So a good assistant has to work out which one you meant. Then, before it says "canceled," it should be able to answer three questions.

[Image 7: three questions]

1. **What did you mean?** Stop talking, or stop the work?
2. **What's already done?** A sent email can't be unsent by saying sorry.
3. **How much did it get to say?** The AI may have written a warning that never finished playing, because you cut it off.

## From taking turns to all at once

A turn-based chat can feel like a walkie-talkie. You speak, then the assistant replies.

The next kind is more like a phone call with someone working at their desk. You're talking, they're talking, and they're typing, all at the same time.

[Image 8: walkie-talkie vs phone call]

That's why I think the next big step isn't only a smarter model. It's the software around the model, which engineers often call the "runtime." It connects the model to tools and can block an action before it runs. In a live conversation, it also needs to track when you spoke, what the assistant actually played out loud, and which actions had already gone through.

So the next time you try a voice assistant, say "stop" in the middle of a task. Then check what it did, not what it said.

What happened when you tried?

---

**Sources**

- DuplexCUA-Bench: https://arxiv.org/abs/2612.32416v2
- OpenAI, GPT-Live delegation guide: https://developers.openai.com/api/docs/guides/live-delegation
- Qwen-Audio-Agent, using GPT-Live 1: https://qwenaudio.github.io/qwen-audio-agent/voice-frontends/gpt-live-1
