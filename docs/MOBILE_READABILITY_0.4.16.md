# PRA 0.4.16 mobile readability changes

Date: 2026-12-22

## RUSH result message
- Added a dedicated `#rushResultMessage` status panel.
- The message after the roulette result is displayed for 4.5 seconds.
- Repeated hits restart the display timer and update the message.
- The panel uses larger, high-contrast text and wraps long milestone messages.

## Short mobile viewport
- For screens at most 560 CSS px wide and at most 760 CSS px high:
  - Compact LCD, character banner, reels, and reserve area.
  - Reduce the reel height and spacing to expose more of the game at once.
  - Make `.action-area` sticky near the bottom with safe-area padding.
  - Keep the existing fixed live HUD at the top, so TOTAL payout remains visible while operating the button.

No game probabilities, payout rules, ranking logic, Supabase configuration, or existing ranking data are changed.
