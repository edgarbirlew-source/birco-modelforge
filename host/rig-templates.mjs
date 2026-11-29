/* ModelForge animal rig templates (Master Animal Asset Library, section 5 and 7; 2026-11-29).

   One reusable skeleton template per body plan, never a humanoid skeleton for an animal. Each template says which
   bones it has, how its legs stand (stance), which joints may bend how far (limits, in degrees from rest), which gaits
   it uses and which clips it gets. The species table maps the library's animals to a template, so Rig it picks the
   right one from the model's title ("Lion", "Nile crocodile") or from an explicit body option.

   Bone names stay the ones the game and other tools already read: hips, chest, neck, head, jaw, tail1.., legFL,
   legFL_knee, legFL_ankle (FL FR RL RR). New bones are added, never renamed: spine, neck2, legFL_toe, legFL_scap
   (shoulder blade helper), legRL_pelvis (hip helper), tail3.., spine chains seg01.., fins, arms. */

export const PLANS = {
  quadruped: { label: 'Four-legged mammal', note: 'deer, horse, cats, dogs, bears, elephants, rodents',
    clips: ['Idle', 'Look', 'Walk', 'Trot', 'Run', 'Backup', 'Jump', 'Swim', 'Sit', 'Lay', 'Sleep', 'GetUp', 'Eat', 'Drink', 'Sniff', 'Shake', 'Scratch', 'Stretch', 'Yawn', 'Attack', 'Swipe', 'Charge', 'RearUp', 'Defend', 'Flinch', 'Death'] },
  primate: { label: 'Primate (knuckle or palm walker)', note: 'gorilla, chimpanzee, orangutan, baboon, monkeys, lemur',
    clips: ['Idle', 'Look', 'Walk', 'Run', 'Sit', 'SitEat', 'Scratch', 'Stand', 'ChestBeat', 'Threat', 'Lay', 'Sleep', 'Eat', 'Drink', 'Flinch', 'Death'] },
  reptile: { label: 'Sprawling reptile or amphibian', note: 'crocodile, alligator, lizards, Komodo dragon, salamander, tortoise',
    clips: ['Idle', 'Bask', 'Look', 'Walk', 'HighWalk', 'Run', 'BellySlide', 'Swim', 'Lunge', 'Snap', 'DeathRoll', 'Hiss', 'Flinch', 'Death'] },
  biped: { label: 'Two-legged animal, level body', note: 'T-rex, raptors, ostrich, emu, roadrunner, kangaroo',
    clips: ['Idle', 'Look', 'Walk', 'Run', 'Sit', 'Lay', 'Sniff', 'Eat', 'Roar', 'Attack', 'TailWhip', 'Flinch', 'Death'] },
  bird: { label: 'Bird (wings and two legs)', note: 'eagles, hawks, owls, parrots, gulls, pigeons; wings spread or folded',
    clips: ['Idle', 'Look', 'Walk', 'Hop', 'Peck', 'Preen', 'Flap', 'Glide', 'Hover', 'Dive', 'TakeOff', 'Land', 'Screech', 'Flinch'] },
  snake: { label: 'Snake (spine chain, no legs)', note: 'cobra, rattlesnake, python, anaconda',
    clips: ['Idle', 'Slither', 'SlitherFast', 'Sidewind', 'Coil', 'Rise', 'Strike', 'Rattle', 'Swim', 'Flinch', 'Death'] },
  fish: { label: 'Fish (side-to-side swimmer)', note: 'sharks, tuna, salmon, clownfish, seahorse uses this with a stiff body',
    clips: ['Idle', 'Swim', 'SwimFast', 'TurnLeft', 'TurnRight', 'Bite', 'Flinch', 'Death'] },
  marine: { label: 'Marine mammal (up-and-down swimmer)', note: 'dolphin, orca, whales, manatee, seal, sea lion',
    clips: ['Idle', 'Swim', 'SwimFast', 'Breach', 'Roll', 'TailSlap', 'Dive', 'Call', 'Flinch', 'Death'] },
  insect: { label: 'Insect (six legs)', note: 'ants, beetles, bees, wasps, mantis, grasshopper, ladybug',
    clips: ['Idle', 'Walk', 'Run', 'Clean', 'Attack', 'Flinch', 'Death'] },
  multileg: { label: 'Many-legged (eight or more)', note: 'spider, tarantula, scorpion, crab, lobster, centipede',
    clips: ['Idle', 'Walk', 'Run', 'Threat', 'Attack', 'Flinch', 'Death'] },
  tentacled: { label: 'Tentacled', note: 'octopus, squid, jellyfish',
    clips: ['Idle', 'Crawl', 'Swim', 'Reach', 'Curl', 'Flinch'] },
  worm: { label: 'Worm or larva (crawling chain)', note: 'earthworm, caterpillar, snail body, slug',
    clips: ['Idle', 'Crawl', 'Inch', 'Rear', 'Flinch'] },
};

/* clip groups shown in the Workbench picker */
export const CATEGORY = {
  Movement: ['Walk', 'Trot', 'Run', 'Backup', 'Jump', 'Swim', 'SwimFast', 'HighWalk', 'BellySlide', 'Slither', 'SlitherFast', 'Sidewind', 'Hop', 'Flap', 'Glide', 'Hover', 'Dive', 'TakeOff', 'Land', 'Crawl', 'Inch', 'TurnLeft', 'TurnRight', 'Breach', 'Roll'],
  Resting: ['Idle', 'Look', 'Bask', 'Sit', 'Lay', 'Sleep', 'GetUp', 'Coil', 'Stand'],
  Behaviour: ['Eat', 'SitEat', 'Drink', 'Sniff', 'Shake', 'Scratch', 'Stretch', 'Yawn', 'Peck', 'Preen', 'Clean', 'Browse', 'Call', 'Curl', 'Reach', 'Rise', 'Rear', 'Screech'],
  'Combat and defence': ['Attack', 'Swipe', 'Charge', 'RearUp', 'Defend', 'Threat', 'ChestBeat', 'Lunge', 'Snap', 'DeathRoll', 'Hiss', 'Strike', 'Rattle', 'Roar', 'TailWhip', 'TailSlap', 'Bite', 'Kick', 'Howl', 'Trumpet'],
  Reactions: ['Flinch', 'Death'],
};
export const categoryOf = clip => Object.entries(CATEGORY).find(([, l]) => l.includes(clip))?.[0] || 'Behaviour';
/* clips that play once (not loops) */
export const ONCE = new Set(['GetUp', 'Death', 'TakeOff', 'Land', 'Jump']);

/* how a leg stands: where its joints sit as a share of the belly height (front / hind), from anatomy references
   (Sisson and Grossman's Anatomy of the Domestic Animals; Hildebrand, Analysis of Vertebrate Structure).
   j1 = elbow / stifle (knee), j2 = carpus (wrist) / hock (ankle), j3 = fetlock or ball of the foot. */
export const STANCE = {
  unguligrade: { F: { j1: .97, j2: .42, j3: .13 }, R: { j1: 1.05, j2: .52, j3: .13 }, toeFlat: false, heel: 8 },   // hooves: horse, deer, giraffe, zebra
  digitigrade: { F: { j1: .93, j2: .22, j3: .07 }, R: { j1: 1.0, j2: .36, j3: .07 }, toeFlat: true, heel: 18 },    // toes: cats, dogs
  plantigrade: { F: { j1: .9, j2: .12, j3: .035 }, R: { j1: .62, j2: .08, j3: .03 }, toeFlat: true, heel: 26 },    // whole foot: bears, raccoons, primates
  graviportal: { F: { j1: .95, j2: .3, j3: .06 }, R: { j1: .75, j2: .28, j3: .06 }, toeFlat: true, heel: 6 },      // pillar legs: elephant, rhino, hippo
  sprawl: { F: { j1: .9, j2: .3, j3: .06 }, R: { j1: .9, j2: .3, j3: .06 }, toeFlat: true, heel: 20 },             // reptiles: legs out to the side
};

/* joint limits, degrees of turn from rest (any direction). Clips never go past them; the QC fails a clip that does. */
export const LIMITS = { hips: 40, spine: 30, chest: 30, neck: 60, neck2: 60, head: 55, jaw: 45, tail: 55, scap: 28, pelvis: 18, upper: 100, lower: 150, meta: 150, toe: 90, wing: 120, fin: 70, seg: 40, arm: 90 };
export function limitOf(bone) {
  if (/_scap$/.test(bone)) return LIMITS.scap; if (/_pelvis$/.test(bone)) return LIMITS.pelvis;
  if (/^leg..$/.test(bone)) return LIMITS.upper; if (/_knee$/.test(bone)) return LIMITS.lower; if (/_ankle$/.test(bone)) return LIMITS.meta; if (/_toe$/.test(bone)) return LIMITS.toe;
  if (/^tail/.test(bone)) return LIMITS.tail; if (/^wing/.test(bone)) return LIMITS.wing; if (/^fin/.test(bone)) return LIMITS.fin; if (/^(seg|arm)\d|^arm/.test(bone)) return LIMITS.seg;
  return LIMITS[bone] ?? 90;
}

/* gaits: phase of each foot in the cycle, share of the cycle each foot is on the ground (duty), stride as a share of
   the leg length, foot lift as a share of the leg length (Hildebrand 1965/1977 gait diagrams) */
export const GAITS = {
  walk: { T: 1.25, duty: .66, phase: { RL: 0, FL: .25, RR: .5, FR: .75 }, stride: .62, lift: .16 },          // lateral-sequence walk
  walkDiag: { T: 1.3, duty: .66, phase: { RL: 0, FR: .25, RR: .5, FL: .75 }, stride: .55, lift: .15 },      // primates: diagonal sequence
  amble: { T: 1.0, duty: .55, phase: { RL: 0, FL: .25, RR: .5, FR: .75 }, stride: .7, lift: .14 },           // elephants: fast walk, never a gallop
  trot: { T: .72, duty: .45, phase: { FL: 0, RR: 0, FR: .5, RL: .5 }, stride: .72, lift: .2 },
  gallop: { T: .5, duty: .32, phase: { RL: 0, RR: .1, FL: .48, FR: .58 }, stride: .95, lift: .28 },          // transverse gallop
  bound: { T: .46, duty: .3, phase: { RL: 0, RR: .04, FL: .5, FR: .54 }, stride: 1.0, lift: .26 },           // rotary/bounding run (cats, weasels)
  sprawlWalk: { T: 1.1, duty: .7, phase: { FL: 0, RR: 0, FR: .5, RL: .5 }, stride: .7, lift: .18 },         // reptiles: diagonal pairs
  bipedWalk: { T: 1.25, duty: .62, phase: { RL: 0, RR: .5 }, stride: .7, lift: .18 },
  bipedRun: { T: .62, duty: .38, phase: { RL: 0, RR: .5 }, stride: 1.15, lift: .3 },
  hop: { T: .7, duty: .4, phase: { RL: 0, RR: 0 }, stride: .5, lift: .25 },
  tripod: { T: .8, duty: .6, phase: { L1: 0, R2: 0, L3: 0, R1: .5, L2: .5, R3: .5 }, stride: .5, lift: .25 },
};

/* the library's animals -> template. stance for legged mammals; specials add clips beyond the template's list. */
const S = (plan, extra = {}) => ({ plan, ...extra });
const UNG = { stance: 'unguligrade', run: 'gallop' }, DIG = { stance: 'digitigrade', run: 'gallop' }, CAT = { stance: 'digitigrade', run: 'bound' }, PLA = { stance: 'plantigrade', run: 'gallop' }, GRA = { stance: 'graviportal', run: 'amble' };
export const SPECIES = [
  // primates
  ['gorilla', S('primate', { stance: 'plantigrade', specials: ['ChestBeat'] })], ['orangutan', S('primate', { stance: 'plantigrade' })], ['chimp', S('primate', { stance: 'plantigrade' })],
  ['baboon', S('primate', { stance: 'plantigrade' })], ['mandrill', S('primate', { stance: 'plantigrade' })], ['monkey', S('primate', { stance: 'plantigrade' })], ['macaque', S('primate', { stance: 'plantigrade' })],
  ['lemur', S('primate', { stance: 'plantigrade' })], ['gibbon', S('primate', { stance: 'plantigrade' })],
  // cats
  ['lion', S('quadruped', { ...CAT, specials: ['Roar', 'Pounce'] })], ['tiger', S('quadruped', { ...CAT, specials: ['Roar', 'Pounce'] })], ['leopard', S('quadruped', { ...CAT, specials: ['Roar', 'Pounce'] })],
  ['cheetah', S('quadruped', { ...CAT, specials: ['Pounce'] })], ['jaguar', S('quadruped', { ...CAT, specials: ['Roar', 'Pounce'] })], ['snow leopard', S('quadruped', { ...CAT, specials: ['Pounce'] })],
  ['cougar', S('quadruped', { ...CAT, specials: ['Pounce'] })], ['puma', S('quadruped', { ...CAT, specials: ['Pounce'] })], ['bobcat', S('quadruped', { ...CAT, specials: ['Pounce'] })], ['lynx', S('quadruped', { ...CAT, specials: ['Pounce'] })],
  ['cat', S('quadruped', { ...CAT, specials: ['Pounce'] })],
  // bears and other plantigrades
  ['panda', S('quadruped', { ...PLA, specials: ['Roar'] })], ['bear', S('quadruped', { ...PLA, specials: ['Roar'] })], ['raccoon', S('quadruped', PLA)], ['beaver', S('quadruped', { ...PLA, specials: ['TailSlap'] })],
  ['otter', S('quadruped', PLA)], ['skunk', S('quadruped', PLA)], ['badger', S('quadruped', PLA)], ['wolverine', S('quadruped', PLA)], ['opossum', S('quadruped', PLA)], ['porcupine', S('quadruped', PLA)],
  ['groundhog', S('quadruped', PLA)], ['wombat', S('quadruped', PLA)], ['tasmanian devil', S('quadruped', PLA)], ['koala', S('quadruped', PLA)], ['sloth', S('quadruped', PLA)], ['anteater', S('quadruped', PLA)],
  ['armadillo', S('quadruped', PLA)], ['pangolin', S('quadruped', PLA)], ['platypus', S('reptile', { stance: 'sprawl' })], ['echidna', S('reptile', { stance: 'sprawl' })],
  ['squirrel', S('quadruped', { ...PLA, run: 'bound' })], ['chipmunk', S('quadruped', { ...PLA, run: 'bound' })], ['rabbit', S('quadruped', { ...DIG, run: 'bound', specials: ['Hop'] })], ['hare', S('quadruped', { ...DIG, run: 'bound' })],
  ['chinchilla', S('quadruped', { ...PLA, run: 'bound' })], ['capybara', S('quadruped', PLA)], ['meerkat', S('quadruped', { ...DIG, specials: ['Stand'] })],
  // dogs and other digitigrades
  ['wolf', S('quadruped', { ...DIG, specials: ['Howl'] })], ['fox', S('quadruped', { ...DIG, specials: ['Pounce'] })], ['coyote', S('quadruped', { ...DIG, specials: ['Howl'] })], ['jackal', S('quadruped', DIG)],
  ['hyena', S('quadruped', DIG)], ['wild dog', S('quadruped', DIG)], ['dingo', S('quadruped', { ...DIG, specials: ['Howl'] })], ['shepherd', S('quadruped', DIG)], ['retriever', S('quadruped', DIG)],
  ['bulldog', S('quadruped', DIG)], ['labrador', S('quadruped', DIG)], ['dog', S('quadruped', DIG)],
  // hoofed
  ['elephant', S('quadruped', { ...GRA, specials: ['Trumpet'] })], ['rhino', S('quadruped', { ...GRA, specials: ['Charge'] })], ['hippo', S('quadruped', { ...GRA, specials: ['Yawn'] })],
  ['giraffe', S('quadruped', { ...UNG, specials: ['Browse'] })], ['okapi', S('quadruped', { ...UNG, specials: ['Browse'] })], ['zebra', S('quadruped', { ...UNG, specials: ['Kick'] })], ['horse', S('quadruped', { ...UNG, specials: ['Kick'] })],
  ['donkey', S('quadruped', { ...UNG, specials: ['Kick'] })], ['mule', S('quadruped', { ...UNG, specials: ['Kick'] })], ['wildebeest', S('quadruped', UNG)], ['gazelle', S('quadruped', { ...UNG, specials: ['Pronk'] })],
  ['impala', S('quadruped', { ...UNG, specials: ['Pronk'] })], ['buffalo', S('quadruped', { ...UNG, specials: ['Charge'] })], ['bison', S('quadruped', { ...UNG, specials: ['Charge'] })], ['warthog', S('quadruped', UNG)],
  ['moose', S('quadruped', { ...UNG, specials: ['Browse'] })], ['elk', S('quadruped', UNG)], ['deer', S('quadruped', UNG)], ['buck', S('quadruped', UNG)], ['goat', S('quadruped', { ...UNG, specials: ['Charge'] })],
  ['sheep', S('quadruped', { ...UNG, specials: ['Charge'] })], ['cow', S('quadruped', UNG)], ['bull', S('quadruped', { ...UNG, specials: ['Charge'] })], ['pig', S('quadruped', UNG)], ['llama', S('quadruped', UNG)],
  ['alpaca', S('quadruped', UNG)], ['camel', S('quadruped', UNG)], ['tapir', S('quadruped', UNG)], ['kangaroo', S('biped', { specials: ['Hop'] })], ['wallaby', S('biped', { specials: ['Hop'] })],
  // reptiles and amphibians
  ['crocodile', S('reptile', { stance: 'sprawl' })], ['alligator', S('reptile', { stance: 'sprawl' })], ['komodo', S('reptile', { stance: 'sprawl' })], ['iguana', S('reptile', { stance: 'sprawl' })],
  ['chameleon', S('reptile', { stance: 'sprawl' })], ['gecko', S('reptile', { stance: 'sprawl' })], ['bearded dragon', S('reptile', { stance: 'sprawl' })], ['lizard', S('reptile', { stance: 'sprawl' })],
  ['tortoise', S('reptile', { stance: 'sprawl', stiffSpine: true })], ['box turtle', S('reptile', { stance: 'sprawl', stiffSpine: true })], ['sea turtle', S('marine', { flippers: true })],
  ['frog', S('reptile', { stance: 'sprawl', specials: ['Hop'] })], ['toad', S('reptile', { stance: 'sprawl', specials: ['Hop'] })], ['salamander', S('reptile', { stance: 'sprawl' })], ['axolotl', S('reptile', { stance: 'sprawl' })],
  ['cobra', S('snake', { specials: ['Hood'] })], ['rattlesnake', S('snake')], ['python', S('snake')], ['anaconda', S('snake')], ['snake', S('snake')],
  // water
  ['dolphin', S('marine')], ['orca', S('marine')], ['whale', S('marine')], ['manatee', S('marine')], ['sea lion', S('marine', { flippers: true })], ['seal', S('marine', { flippers: true })],
  ['walrus', S('marine', { flippers: true })], ['sea otter', S('marine')], ['shark', S('fish')], ['stingray', S('fish', { flat: true })], ['manta', S('fish', { flat: true })], ['tuna', S('fish')], ['salmon', S('fish')],
  ['clownfish', S('fish')], ['seahorse', S('fish', { stiff: true })], ['fish', S('fish')], ['octopus', S('tentacled', { arms: 8 })], ['squid', S('tentacled', { arms: 10 })], ['jellyfish', S('tentacled', { arms: 8, hanging: true })],
  ['lobster', S('multileg', { legs: 10 })], ['crab', S('multileg', { legs: 10 })],
  // birds
  ['eagle', S('bird')], ['hawk', S('bird')], ['falcon', S('bird')], ['owl', S('bird')], ['raven', S('bird')], ['crow', S('bird')], ['parrot', S('bird')], ['macaw', S('bird')], ['cockatoo', S('bird')], ['toucan', S('bird')],
  ['flamingo', S('bird')], ['peacock', S('bird')], ['pelican', S('bird')], ['penguin', S('bird', { flightless: true })], ['woodpecker', S('bird')], ['hummingbird', S('bird', { specials: ['Hover'] })],
  ['cardinal', S('bird')], ['blue jay', S('bird')], ['pigeon', S('bird')], ['swan', S('bird')], ['seagull', S('bird')], ['gull', S('bird')], ['chicken', S('bird', { flightless: true })], ['rooster', S('bird', { flightless: true })],
  ['turkey', S('bird', { flightless: true })], ['duck', S('bird')], ['goose', S('bird')], ['emu', S('biped')], ['ostrich', S('biped')], ['roadrunner', S('biped')],
  ['pteranodon', S('bird')], ['pterosaur', S('bird')], ['dragon', S('bird')], ['bat', S('bird')],
  // dinosaurs
  ['t-rex', S('biped', { specials: ['Roar'] })], ['trex', S('biped', { specials: ['Roar'] })], ['tyrannosaur', S('biped', { specials: ['Roar'] })], ['raptor', S('biped')], ['utahraptor', S('biped')],
  ['brachiosaur', S('quadruped', { ...GRA, specials: ['Browse'] })], ['triceratops', S('quadruped', { ...GRA, specials: ['Charge'] })], ['stegosaur', S('quadruped', { ...GRA, specials: ['TailWhip'] })],
  // insects and small creatures
  ['butterfly', S('insect', { legs: 6, wings: true })], ['dragonfly', S('insect', { legs: 6, wings: true })], ['honeybee', S('insect', { legs: 6, wings: true })], ['bumblebee', S('insect', { legs: 6, wings: true })],
  ['bee', S('insect', { legs: 6, wings: true })], ['wasp', S('insect', { legs: 6, wings: true })], ['ant', S('insect', { legs: 6 })], ['ladybug', S('insect', { legs: 6 })], ['grasshopper', S('insect', { legs: 6 })],
  ['mantis', S('insect', { legs: 6 })], ['beetle', S('insect', { legs: 6 })], ['firefly', S('insect', { legs: 6 })], ['tarantula', S('multileg', { legs: 8 })], ['spider', S('multileg', { legs: 8 })],
  ['scorpion', S('multileg', { legs: 8, tail: true })], ['centipede', S('multileg', { legs: 30 })], ['caterpillar', S('worm')], ['earthworm', S('worm')], ['worm', S('worm')], ['snail', S('worm')], ['slug', S('worm')],
];
/* the template for a model title (longest matching name wins, so "sea lion" beats "lion", "snow leopard" beats "leopard") */
export function speciesOf(title = '') {
  const t = ' ' + String(title).toLowerCase().replace(/[_-]+/g, ' ') + ' ';
  let best = null;
  for (const [name, s] of SPECIES) { const re = new RegExp('[^a-z]' + name.replace(/[-\s]+/g, '[\\s-]*') + '(s|es)?[^a-z]'); if (re.test(t) && (!best || name.length > best[0].length)) best = [name, s]; }
  return best ? { species: best[0], ...best[1] } : null;
}
