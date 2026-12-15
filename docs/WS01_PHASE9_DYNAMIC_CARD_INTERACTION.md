# WS-01 Phase 9 — Dynamic capability-card interaction

## Scope and ownership

WS-01 owns the 3D Companion's transient visual response to capability-card interactions.
Chat 05 remains the owner of capability-card markup, metadata, availability, catalogue
and explorer state. This phase does not modify Chat 05 components or styles. It consumes
the existing semantic DOM contract: a `.cos-capability-explorer` containing
`article.cos-capability-card[data-capability-id]`, with a
`.cos-capability-card__action` button for selectable cards.

Chat 02 / Chat 07 retain landing composition and placement. No navigation, authorization,
capability execution, recommendation, registry or task-state behavior is added.

## Interaction behavior

- Pointer hover over a selectable card: Companion briefly points at it and shows a
  curious expression.
- Keyboard focus on the card's Explore button: the same reaction is available without
  pointer input.
- Explore button activation: Companion presents the selected card with a friendly
  expression; the selection reaction is transient and then returns to the still-active
  hover/focus reaction or neutral idle.
- Leaving the card and moving focus away restores the baseline presentation.
- Unavailable cards and cards without an Explore action do not trigger a reaction.

The renderer uses delegated DOM listeners, so dynamically rendered/replaced cards are
observed without modifying the card owner’s component or attaching per-card listeners.

## State priority and safety

Authoritative companion task state and voice activity take priority over card reactions.
Card input is ignored unless the companion is idle or has not yet received a state
projection, and while reduced motion, active listening, audio playback or speech is
active. An authoritative state, speech, interrupt or voice-activity event cancels any
transient card reaction immediately.

The adapter accepts only bounded capability IDs and a strict v1 UTC event envelope.
Card events only alter transient expression, gesture and holographic emphasis. They
never set companion task state, task sequence, status version, access, availability,
routing or execution state. The card owner’s backend policy remains authoritative.

## Verification

- Pure unit tests cover event validation and deterministic reaction mapping.
- Generated-GLB browser acceptance covers pointer hover, keyboard focus, selection,
  reset behavior, unavailable-card suppression and authoritative-state priority.
- Reduced-motion behavior remains governed by the existing renderer motion preference.
