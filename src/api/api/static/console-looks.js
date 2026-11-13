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

// Ten variants of Neon Glass, for version 2 of the console only (v2: true). Their styles are in console2.css, which version 1
// never loads, and they are a list of their own, so version 1 and its gallery see exactly the looks above.
// The violet stays in every one. What varies is the type, the sizes, the density and the shapes.
export const LOOKS_V2 = [
  { id: 'glassmono', v2: true, letter: 'A', name: 'Glass Terminal', fonts: 'JetBrains Mono', line: 'One monospace face for everything. Dense rows, small corners, hairline borders. The only glow is the cursor.' },
  { id: 'glassgrotesk', v2: true, letter: 'B', name: 'Glass Product', fonts: 'Geist, Geist Mono', line: 'A modern product dashboard: medium density, soft panels with faint borders, round corners.' },
  { id: 'glassplex', v2: true, letter: 'C', name: 'Glass Engineering', fonts: 'IBM Plex Sans, IBM Plex Mono', line: 'Precise and technical: thin rules between blocks, labels in monospace capitals.' },
  { id: 'glassdisplay', v2: true, letter: 'D', name: 'Glass Editorial', fonts: 'Space Grotesk, Inter', line: 'Large titles and large numbers with airy spacing. Fewer, bigger things per screen.' },
  { id: 'glassserif', v2: true, letter: 'E', name: 'Glass Research house', fonts: 'Instrument Serif, Inter, IBM Plex Mono', line: 'Serif titles and numbers, thin borders, generous margins. A research publication in neon.' },
  { id: 'glasscompact', v2: true, letter: 'F', name: 'Glass Desk', fonts: 'DM Sans, DM Mono', line: 'The most on one screen: small type, tight rows, square corners, table gridlines. Violet only on the cursor and the selected key.' },
  { id: 'glasshud', v2: true, letter: 'G', name: 'Glass Console', fonts: 'Chakra Petch, Martian Mono', line: 'Capitals with wide spacing, cut corners on panels, a thin neon line on the cursor. The strongest terminal character.' },
  { id: 'glasssoft', v2: true, letter: 'H', name: 'Glass Calm', fonts: 'Manrope', line: 'Larger type, pill-shaped switches and keys, soft borders, a slightly muted violet.' },
  { id: 'glassoutline', v2: true, letter: 'I', name: 'Glass Wireframe', fonts: 'Sora, Geist Mono', line: 'Panels have no fill, only a thin violet outline. A lot of empty space. Neon line art.' },
  { id: 'glassbold', v2: true, letter: 'J', name: 'Glass Statement', fonts: 'Outfit, Inter', line: 'Heavy titles, very large numbers, a violet-to-blue gradient on titles and on the selected line.' },
];
