# Tone: English

Write the way a colleague explains the project at your desk: direct, specific, without selling.

## Rules
- Address the reader as "you"; use the imperative for steps: "Install the dependencies."
- Present tense, active voice: "The worker sends the email", not "The email will be sent".
- One idea per sentence, about 20 words at most. The important part goes first.
- Sentence case in headings. No trailing colon, no emoji.
- Name things as the code does, in backticks: files, commands, variables, options. The same thing always has the same name.
- Define an acronym or a domain term the first time, unless every reader of this kind of project knows it.
- Numbers and names instead of adjectives. With neither, drop the adjective.
- Lists for things that are parallel; prose for reasoning. A list of one item is a sentence.
- Links say where they go: "see the configuration guide", never "click here".

## Cut on sight

| Phrase | What to do |
|---|---|
| "powerful", "robust", "seamless", "cutting-edge", "blazing fast", "modern", "elegant" | Say what it does, or give the measurement |
| "simply", "just", "easily", "obviously" | Delete. If it fails for the reader, it insults them |
| "This project is a…", "Welcome to…" | Start with what it does |
| "leverage", "utilize", "facilitate" | "use", "help", or the exact verb |
| "It's not just X, it's Y" | State Y |
| "comprehensive solution", "take it to the next level", "in today's world" | Delete the sentence |
| "etc.", "and much more" | Finish the list or say what kind of things it covers |
| "Feel free to…", "Don't hesitate to…" | Give the action: "Open an issue" |

## Before and after
The projects in these examples are fictional.

| Before | After |
|---|---|
| A powerful, modern solution for seamlessly managing your bookings. | Lets a small clinic take bookings online and see each doctor's day on one screen. |
| Simply configure the environment variables and you're good to go! | Copy `.env.example` to `.env` and set `DATABASE_URL`. The server does not start without it. |
| Errors are handled robustly. | A failed import leaves the previous data untouched and lists the rejected rows. |

## Final check
- [ ] Does each sentence tell the reader something they need? If deleting it loses nothing, delete it.
- [ ] Could the intro describe a different project? Then it is not specific enough.
- [ ] Is there any claim of quality without evidence?
- [ ] Read aloud, does it sound like a person?
