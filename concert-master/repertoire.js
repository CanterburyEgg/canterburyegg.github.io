/**
 * CONCERT MASTER — Built-in repertoire (shared by the game and the audit sandbox)
 */

// Setlist order = easiest -> hardest (by computed HARD rating). `wip: true` songs only appear in Rehearsal mode.
// `previewStart` (seconds) overrides the auto-picked looping preview window on Song Select.
export const BUILTIN_REPERTOIRE = [
  {
    id: 'sound-of-guthix',
    composer: 'Adam Bond',
    title: 'The Sound of Guthix',
    ensemble: 'RuneScape 3 · Orchestral Soundtrack',
    url: 'https://runescape.wiki/images/The_Sound_of_Guthix.ogg',
    sidecarUrl: './audio/sound-of-guthix.cadenza.json?v=cm497',
    previewStart: null,
  },
  {
    id: 'sevens',
    composer: 'Samuel R. Hazo',
    title: 'Sevens',
    ensemble: 'Symphonic Wind Ensemble · Reference Recording',
    url: 'https://s3.amazonaws.com/halleonard-audio/04002326.mp3',
    sidecarUrl: './audio/sevens.cadenza.json?v=cm497',
    // (section charts: ./audio/sevens.<part>.cadenza.json; see scripts/sections.py)
    parts: ['upper-winds', 'upper-brass', 'low-winds', 'percussion'],
    previewStart: null,
  },
  {
    id: 'ride',
    composer: 'Samuel R. Hazo',
    title: 'Ride',
    ensemble: 'Symphonic Wind Ensemble · Reference Recording',
    url: 'https://s3.amazonaws.com/halleonard-audio/48007049.mp3',
    sidecarUrl: './audio/ride.cadenza.json?v=cm497',
    // (section charts: ./audio/ride.<part>.cadenza.json; built from the full score's own staves, Dec 10)
    parts: ['upper-winds', 'upper-brass', 'low-winds', 'percussion'],
    previewStart: null,
  },
  {
    id: 'what-we-do',
    composer: 'Michael Manning',
    title: 'What We Do',
    ensemble: 'RuneScape 3 · Orchestral Soundtrack',
    url: 'https://runescape.wiki/images/What_We_Do.ogg',
    sidecarUrl: './audio/what-we-do.cadenza.json?v=cm497',
    previewStart: null,
  },
  {
    id: 'arabesque',
    composer: 'Samuel R. Hazo',
    title: 'Arabesque',
    ensemble: 'Symphonic Wind Ensemble · Reference Recording',
    url: 'https://s3.amazonaws.com/halleonard-audio/04002784.mp3',
    sidecarUrl: './audio/arabesque.cadenza.json?v=cm497',
    // (section charts: ./audio/arabesque.<part>.cadenza.json; notes from the PDF, strings left out, who plays where and
    // the percussion from the official band score, Dec 15)
    parts: ['upper-winds', 'upper-brass', 'low-winds', 'percussion'],
    previewStart: null,
  },
  {
    id: 'jupiter',
    composer: 'Gustav Holst',
    title: 'Jupiter, the Bringer of Jollity',
    ensemble: 'United States Air Force Band · Wind Ensemble',
    url: './audio/jupiter.ogg',
    sidecarUrl: './audio/jupiter.cadenza.json?v=cm497',
    previewStart: null,
  },
  {
    id: 'mars',
    composer: 'Gustav Holst',
    title: 'Mars, the Bringer of War',
    ensemble: 'United States Air Force Band · Wind Ensemble',
    url: './audio/mars.play.ogg',
    sidecarUrl: './audio/mars.cadenza.json?v=cm497',
    previewStart: null,
  },
  {
    id: 'mercury',
    composer: 'Gustav Holst',
    title: 'Mercury, the Winged Messenger',
    ensemble: 'United States Air Force Band · Wind Ensemble',
    url: './audio/mercury.ogg',
    sidecarUrl: './audio/mercury.cadenza.json?v=cm497',
    // (section charts, Dec 21: the recording is Merlin Patterson's band transcription, our score the orchestral one; the
    // strings' lines go to the winds by sections.strings_to_band)
    parts: ['upper-winds', 'upper-brass', 'low-winds', 'percussion'],
    previewStart: null,
  },
  {
    id: 'gnome-village-2',
    composer: 'Ian Taylor & Adam Bond',
    title: 'Gnome Village II',
    ensemble: 'RuneScape 3 · Orchestral Soundtrack',
    url: 'https://runescape.wiki/images/Gnome_Village_II.ogg',
    sidecarUrl: './audio/gnome-village-2.cadenza.json?v=cm497',
    previewStart: null,
  },
  {
    id: 'sea-shanty-2',
    composer: 'Ian Taylor & Adam Bond',
    title: 'Sea Shanty II',
    ensemble: 'RuneScape 3 · Orchestral Soundtrack',
    url: 'https://runescape.wiki/images/Sea_Shanty_II.ogg',
    sidecarUrl: './audio/sea-shanty-2.cadenza.json?v=cm497',
    previewStart: null,
  },
  {
    id: 'maslanka4',
    composer: 'David Maslanka',
    title: 'Symphony No. 4',
    ensemble: 'Wind Ensemble & Organ · Complete Performance',
    url: './audio/maslanka-symphony-4.mp3',
    sidecarUrl: './audio/maslanka-symphony-4.cadenza.json?v=cm497',
    previewStart: null,
    wip: true,
  },
];
