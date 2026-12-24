# Five fictional calls | AVA Voice

**SIMULATION ONLY · Customer confirmed=false**  
These are read-aloud scripts. The JSON carries the matching contact details and Toronto times in February 2032. Each caller is fictional. No call, calendar entry or message goes out.

## 1. A showing request and a cancellation

**Avery Sample** · “Can I see Unit 1 on Tuesday, February 3 at ten in the morning? My number is 905-555-0111.”

**AVA** · “I’ve recorded your request for Tuesday at ten. Please wait for the realtor before heading over.”

**Later, Avery** · “My plans changed. Could you cancel that request?”

**Presenter cue** · [clean-fixture](fixtures/clean-fixture.json) starts with one request. After a human approves it, the lab can simulate both checks. The operator then cancels the same item. The last line is a cue for the operator. Voice has no cancellation command here.

## 2. The agent says yes, but the checks are missing

**Jordan Example** · “I’d like to see Unit 2 on Tuesday, February 3 at noon. It’s Jordan at 905-555-0112.”

**Jordan** · “The agent said noon works. Can I head over?”

**AVA** · “Please wait. We still need to verify the time with the agent’s calendar and the listing side.”

**Presenter cue** · [provider-block](fixtures/provider-block.json) keeps the request open. The agent's approval alone cannot promise access to a home.

## 3. A correction after approval

**Morgan Sample** · “Could I see Unit 3 on Tuesday, February 3 at two? I’m at 905-555-0113.”

**AVA** · “I’ve recorded Unit 3 for Tuesday at two. The realtor still needs to review it.”

**Later, Morgan** · “Sorry, I mixed them up. I meant Unit 4 on Wednesday the fourth at ten thirty in the morning.”

**AVA** · “I’ll flag the change for review. Please wait for a new approval before making plans.”

**Presenter cue** · [correction](fixtures/correction.json) pauses after the first request for human approval. The second snapshot stays on hold until reviewed. Follow the original item as its time and property change. The old approval no longer applies.

## 4. Two times and a callback

**Riley Example** · “Could someone call me at 905-555-0114 about Unit 5? I might want Thursday the fifth at eleven in the morning.”

**Riley** · “Or maybe three in the afternoon. Can we talk first?”

**AVA** · “I’ll leave this for a person to check. Neither time is booked.”

**Presenter cue** · [manual-review-conflict](fixtures/manual-review-conflict.json) deliberately gives both versions the same revision. The first stays in Voice review. The second is rejected. The Desk stays empty for this call.

## 5. A callback without a showing

**Casey Sample** · “I’m just asking about parking. Could the agent call me at 905-555-0115? I’m not ready to tour.”

**AVA** · “Your callback request is queued for review. No showing was requested.”

**Presenter cue** · [callback-only](fixtures/callback-only.json) belongs in the callback queue. Check it after reopening, with no showing attached.

Use the recorded or queued lines only after the matching signed read succeeds. If a reply is uncertain, say “I can’t verify that yet. This needs a manual check.”
