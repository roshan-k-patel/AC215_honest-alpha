// The looks the console can wear. DEFAULT_LOOK is the one a new visitor gets. Each id matches a :root[data-look] block in console.css.
export const LOOK_KEY = 'ha-console-look-2';   // changed when the default changes, so every browser starts on the new default
export const DEFAULT_LOOK = 'deck';
export const LOOKS = [
  { id: 'instrument', name: 'Instrument', line: 'Matte graphite shell a step lighter than the screen, flat keys, one amber accent. The frame recedes.' },
  { id: 'alloy', name: 'Alloy', line: 'Handheld cleaned up: cool aluminium shell, flat keys, orange only on the screen.' },
  { id: 'deck', name: 'Deck', line: 'The screen takes the full width. The eight menu keys sit in a row under it, like the number row. The default.' },
  { id: 'deckgraphite', name: 'Deck Graphite', line: 'The Deck layout in neutral greys with one blue accent.' },
  { id: 'amber', name: 'Amber Terminal', line: 'Dark navy and amber, monospace.' },
  { id: 'phosphor', name: 'Phosphor', line: 'A green-screen terminal: square corners, glowing text, scan lines.' },
  { id: 'desk', name: 'Trading Desk', line: 'Black and orange, dense, edge to edge. The menu is a key bar across the top.' },
  { id: 'arcade', name: 'Arcade', line: 'A game menu: big rounded buttons and neon on deep purple.' },
  { id: 'hud', name: 'Cockpit', line: 'A heads-up display: cyan lines, cut corners, wide spacing.' },
  { id: 'ledger', name: 'Paper Ledger', line: 'Light and ruled, serif headings, navy ink. The traditional one.' },
  { id: 'graphite', name: 'Graphite', line: 'Neutral greys with one blue accent, sans-serif. The quiet one.' },
  { id: 'handheld', name: 'Handheld', line: 'A light plastic shell with chunky buttons around a dark screen.' },
  { id: 'glass', name: 'Neon Glass', line: 'A modern developer tool: violet glow, soft panels, sans-serif.' },
  { id: 'blueprint', name: 'Blueprint', line: 'An engineering drawing: grid paper, white lines, yellow marks.' },
];
