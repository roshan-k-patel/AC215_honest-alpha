// The looks the console can wear. DEFAULT_LOOK is the one a new visitor gets. Each id matches a :root[data-look] block in console.css.
export const LOOK_KEY = 'ha-console-look-3';   // changed when the default changes, so every browser starts on the new default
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
  { id: 'glasshud', v2: true, letter: 'G', name: 'Glass Console', fonts: 'Chakra Petch, Martian Mono', line: 'Type: capitals with wide spacing for titles and labels, a wide mono for data. Surround: a bezel, with cut corners on the frame, a thin glowing violet line along its edge and faint scan lines on the screen. Inside the frame, a dim violet glow at the top. The page outside is plain and dark. Cursor effect: quick fade with the button (card 17).' },
  { id: 'glasssoft', v2: true, letter: 'H', name: 'Glass Calm', fonts: 'Manrope', line: 'Type: larger and rounder, with pill-shaped switches and keys and a slightly muted violet. Surround: a glass window, floating and translucent, in front of two large blurred fields of violet and blue.' },
  { id: 'glassoutline', v2: true, letter: 'I', name: 'Glass Wireframe', fonts: 'Sora, Geist Mono', line: 'Type: wide titles, labels and numbers in mono, a lot of empty space. Surround: every panel is a thin violet line with no fill, inside the cut-corner frame of G. A fine dot grid fills the frame and shows through. The page outside is plain and dark. Cursor effect: frame fade, button steady (card 13).' },
  { id: 'glassbold', v2: true, letter: 'J', name: 'Glass Statement', fonts: 'Outfit, Inter', line: 'Type: heavy titles and very large numbers, a violet-to-blue gradient on titles and the selected line. Surround: a gradient edge, a 2px violet-to-blue border around the frame on a dark vignette.' },
  // K to O are built from G (the bezel), P and Q from I (unfilled panels), and R is G with roomier proportions
  { id: 'glasshudgeist', v2: true, letter: 'K', name: 'Console Geist', fonts: 'Geist, Geist Mono', line: 'Type: Geist, with small mono capitals for labels. Background, inside the frame: a fine square line grid in faint violet that fades towards the edges. Cursor effect: quick fade with the button (card 17).' },
  { id: 'glasshudplex', v2: true, letter: 'L', name: 'Console Plex', fonts: 'IBM Plex Sans, IBM Plex Mono', line: 'Type: IBM Plex, labels and numbers in its mono. Background, inside the frame: very faint diagonal hairlines. Cursor effect: frame soft blink, button steady (card 14).' },
  { id: 'glasshudmono', v2: true, letter: 'M', name: 'Console Mono', fonts: 'JetBrains Mono', line: 'Type: one monospace face throughout. Background, inside the frame: near-black with one soft band of violet light along the top. Scan lines on the screen. Cursor effect: quick fade with the button (card 17).' },
  { id: 'glasshudgrotesk', v2: true, letter: 'N', name: 'Console Grotesk', fonts: 'Space Grotesk, Inter, JetBrains Mono', line: 'Type: larger grotesk titles, Inter body, mono numbers. Background, inside the frame: faint concentric rings, like a radar. Cursor effect: slow fade with the button (card 16).' },
  { id: 'glasshudsora', v2: true, letter: 'O', name: 'Console Sora', fonts: 'Sora, Manrope, DM Mono', line: 'Type: wide titles in capitals, a round body face, mono numbers. Background, inside the frame: sparse vertical hairlines at uneven spacing, fading at the top and the bottom. Cursor effect: blink with the button (card 18).' },
  { id: 'glassoutlineaurora', v2: true, letter: 'P', name: 'Outline Aurora', fonts: 'Geist, Geist Mono', line: 'Type: as Console Geist. Background, inside the cut-corner frame: no pattern. A smooth dark field with two large soft glows, violet at the top left and blue at the bottom right. Cursor effect: quick fade with the button (card 17).' },
  { id: 'glassoutlinenight', v2: true, letter: 'Q', name: 'Outline Night', fonts: 'Geist, Geist Mono', line: 'Type: Geist, labels and numbers in its mono. Background, inside the cut-corner frame: a deep near-black with a soft vignette and one thin line of violet light across it. Cursor effect: quick fade with the button (card 17).' },
  { id: 'glasshudroomy', v2: true, letter: 'R', name: 'Console, roomier', fonts: 'Chakra Petch, Martian Mono', line: 'The same as Glass Console (G) except its proportions: about 8% larger, larger labels with less tracking, larger titles and data, taller keys, switches and rows. Cursor effect: slow fade with the button (card 16).' },
  { id: 'glasscalmframe', v2: true, letter: 'S', name: 'Calm, framed', fonts: 'Manrope', line: 'Glass Calm (H) on the inside: larger round type, pill-shaped switches and keys, a muted violet. Around it, the Glass Console (G) frame: cut corners and a thin glowing edge line, on a plain dark page. Cursor effect: frame fade, button steady (card 13).' },
  { id: 'glasshudmanrope', v2: true, letter: 'T', name: 'Console Manrope', fonts: 'Manrope, Martian Mono', line: 'Glass Console in every size, frame and effect, with the typeface of Calm.' },
];
