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
  { id: 'glassmono', v2: true, letter: 'A', name: 'Glass Terminal', fonts: 'JetBrains Mono', line: 'Type: one monospace face, small and dense, with hairline borders. Surround: a terminal window, with a title strip and three dots at the top, a status line at the foot, and a near-black page.' },
  { id: 'glassgrotesk', v2: true, letter: 'B', name: 'Glass Product', fonts: 'Geist, Geist Mono', line: 'Type: a product dashboard face at medium density, numbers in its mono. Surround: full bleed. No frame and no margin: the console fills the window, the menu flush to the left edge.' },
  { id: 'glassplex', v2: true, letter: 'C', name: 'Glass Engineering', fonts: 'IBM Plex Sans, IBM Plex Mono', line: 'Type: precise and technical, labels in monospace capitals, a rule above every block. Surround: a drafting frame, with a dotted grid on the page, registration marks at the corners and a ruled line with ticks under the top bar.' },
  { id: 'glassdisplay', v2: true, letter: 'D', name: 'Glass Editorial', fonts: 'Space Grotesk, Inter', line: 'Type: large titles and large numbers with airy spacing. Surround: a floating sheet, with a wide margin, a large corner radius and a still violet-to-blue aurora behind it.' },
  { id: 'glassserif', v2: true, letter: 'E', name: 'Glass Research house', fonts: 'Instrument Serif, Inter, IBM Plex Mono', line: 'Type: serif titles and serif numbers, set large, with mono data. Surround: a document, centred at most about 1280px wide on a darker page, with a double rule under the top bar.' },
  { id: 'glasscompact', v2: true, letter: 'F', name: 'Glass Desk', fonts: 'DM Sans, DM Mono', line: 'Type: the most on one screen, with small type, tight rows and table gridlines. Violet only on the cursor and the selected key. Surround: a workstation, full bleed and square, with a top strip, a status line and a divider between every region.' },
  { id: 'glasshud', v2: true, letter: 'G', name: 'Glass Console', fonts: 'Chakra Petch, Martian Mono', line: 'Type: capitals with wide spacing for titles and labels, a wide mono for data. Surround: a bezel, with cut corners on the frame, a thin glowing violet line along its edge and faint scan lines on the screen.' },
  { id: 'glasssoft', v2: true, letter: 'H', name: 'Glass Calm', fonts: 'Manrope', line: 'Type: larger and rounder, with pill-shaped switches and keys and a slightly muted violet. Surround: a glass window, floating and translucent, in front of two large blurred fields of violet and blue.' },
  { id: 'glassoutline', v2: true, letter: 'I', name: 'Glass Wireframe', fonts: 'Sora, Geist Mono', line: 'Type: wide titles, labels and numbers in mono, a lot of empty space. Surround: outline only. The frame and every panel are a thin violet line with no fill, on a fine dot grid that shows through.' },
  { id: 'glassbold', v2: true, letter: 'J', name: 'Glass Statement', fonts: 'Outfit, Inter', line: 'Type: heavy titles and very large numbers, a violet-to-blue gradient on titles and the selected line. Surround: a gradient edge, a 2px violet-to-blue border around the frame on a dark vignette.' },
];
