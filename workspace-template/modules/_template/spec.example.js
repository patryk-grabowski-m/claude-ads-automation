/* Example spec for engine/template.js: one module = one spec. Copy to modules/<id>/spec.js and adapt.
   A hook module is one short scene (hook / screen / cards, 2-4 s); a meat module is several scenes; a CTA module is
   one 'final' scene. Use the same music block (file, bpm, offset, drop) in every module of a round and end each
   module on a bar line ('g:' multiple of 8), so the cuts in assembled ads land on bars.
   This example is a whole video; take the scenes you need.
   Box names ("Dashboard", "Dashboard_Stats", ...) come from ui/boxes.js (python tools/capture.py --list).
   Times: seconds, "vo:b" (start of voice-over line b), "vo:b.end", "g:N" (Nth eighth note after music.drop). */
window.SPEC = {
  id: 'M1',
  title: 'Example module',

  // music file relative to the workspace; bpm + drop from tools/beats.py (drop = second on the video timeline).
  // Leave music: null for a quiet generated pad.
  music: { file: 'music/track.mp3', bpm: 120, drop: 0.5, offset: 0 },

  // voice-over: file + lines from voiceover.json (tools/tts.py). "at" = where the line plays on the video
  // timeline (default: start + offset). Leave ~1 s before the last line (the brand line).
  vo: {
    file: 'modules/M1/voiceover.wav',
    lines: [
      { id: 'a', at: 0.3, start: 0.12, dur: 2.4, text: 'Your day has not started and the inbox is already full.' },
      { id: 'b', at: 3.4, start: 3.10, dur: 2.9, text: 'Clients book appointments themselves, even at night.' },
      { id: 'c', at: 7.2, start: 6.90, dur: 3.1, text: 'Everything about your business on one screen.' },
      { id: 'd', at: 11.4, start: 11.1, dur: 2.2, text: 'You do the work. Leave the admin to us.' },
      { id: 'e', at: 14.6, start: 14.3, dur: 1.4, text: 'Your Product.' },
    ],
  },

  scenes: [
    // hook: headline + up to 4 product cards landing one by one
    { type: 'hook', at: 0, lines: ['Your day has not started', 'and the inbox is <u>full</u>.'], cards: ['Notification_1', 'Notification_2', 'Notification_3'] },

    // screen: a product screen in a card. view = crop [x, y, w, h] in screen pixels; steps = camera moves;
    // marks = accent frames (rect or a part name); clicks = cursor + click; cards = side cards in band px (1080×1350)
    { type: 'screen', at: 'vo:b-0.2', kicker: '01 — Booking', lines: ['Clients book <u>themselves</u>.'], box: 'Booking',
      view: [0, 0, 1440, 900],
      steps: [{ at: 'vo:b+1.4', view: [320, 120, 900, 600] }],
      clicks: [{ at: 'vo:b+2.0', x: 760, y: 420 }],
      marks: [{ at: 'vo:b+2.2', rect: [700, 390, 160, 60] }] },

    // cards: 1–3 cards stacked under the headline
    { type: 'cards', at: 'vo:c-0.2', kicker: '02 — Dashboard', lines: ['Everything on <u>one screen</u>.'], cards: ['Dashboard_Stats', 'Dashboard_Tasks'] },

    // summary: grid of captures from the whole product
    { type: 'summary', at: 'vo:d-0.2', lines: ['You do the work.', 'Leave the admin to <u>us</u>.'], cards: ['Dashboard', 'Booking', 'Dashboard_Stats', 'Dashboard_Tasks'] },

    // final: curtain -> logo (on the brand line) -> CTA -> URL
    { type: 'final', at: 'vo:e-1.2', logo: 'vo:e', cta: 'Book a demo', url: 'example.com/demo' },
  ],

  end: 'vo:e.end+4.5',   // the CTA card stays at least 4 s
};
