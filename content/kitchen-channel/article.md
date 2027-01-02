# Software That Grows With Everyday Life

*How Muse Charm brought two forgotten devices back to life in my kitchen.*

I lost a game of Animal Crossing Monopoly to Jasper and told my Muse Charm, “We played Animal Crossing Monopoly. Jasper won the game.”

Soon the result was on our kitchen TV, complete with an illustration of the two of us. Apparently losing a board game now comes with its own digital billboard.

![Kitchen TV – Monopoly](images/kitchen-tv-monopoly.jpg)

*The real thing: our old Toshiba, above the rice cooker.*

The best part was Jasper’s reaction. When he saw himself on the kitchen TV, he was delighted all over again. The game was over, but that little moment of joy had found a second life on the Kitchen Channel. It was now something the three of us could look at and remember together.

**As life unfolds, software takes shape.**

## Coding where life happens

Vibe coding usually still starts with a development session: open the laptop, open the editor, describe what you want to build. With Muse Charm, I found myself doing something different. I was actually using the app in the kitchen when ideas for changing it came up.

“Make the clock bigger.” “Let the picture fill the frame.” “Show me a preview before you put it on the TV.” I could say these things while cooking. Muse would work on the app, and I could check the result later.

I call this *ambient coding*. The intent is captured in real time; the engineering happens in the background. The interesting bit is that I can change the software right where I use it, without making a special trip to my desk.

## A channel for the kitchen

An old Toshiba TV and a Xiaomi Mi Box 4S had been gathering dust for about five years. My first thought was to make a dashboard. Then I realized the kitchen doesn't really need another app for me to manage.

What it needs is the digital equivalent of a fridge note: a clock, the weather, and a few things we need to remember today. Big enough to read from across the room, with no reason to pick up a phone.

![today.png](images/today.png)

*Today: the digital fridge note.*

It also doubles as a menu board. Today's lunch was hot pot and steamed rice.

![Kitchen TV – lunch menu](images/kitchen-tv-lunch.jpg)

*The lunch menu on the actual TV.*

The other half is less practical and more fun. The Now view is our little family channel: a game result, the football match we're looking forward to, or a weekend hike. In the kitchen, the family schedule and the family album can share the same screen. No one has to sit down and curate a slideshow.

## Old hardware, new life

The Mi Box was old enough that modern kiosk browsers wouldn't install. So instead of upgrading the hardware, we built a smaller client: a 13 KB WebView app that displays HTML and pictures. Muse does the heavy lifting in its backend VM, Home Link provides the connection into my home network, and the Mi Box sends the picture to the Toshiba over HDMI.

![diagram.png](images/diagram.png)

*From a spoken request to the screen.*

We kept one engineering rule: **emulator first, TV second.** Muse renders the dashboard in a browser, I review the preview, and then we push the change. Even my kitchen TV has a staging environment.

The TV hasn't gained any computing power; we just gave it an entirely new job.

I think that's what I like about the Kitchen Channel. It can be useful on an ordinary weekday, and a bit ridiculous on Monopoly night. When we need something else from it, I can just say so.
