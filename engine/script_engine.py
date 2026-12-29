"""VELUM Documentary Retention Script Architect (prompts/retention_script.md).

Generates hyper-dense, story-driven scene-by-scene documentary scripts for:
- Shorts (9:16, strictly ~85-108 words / ~28-35s at +16%, seamless infinite loop)
- Long-form (16:9, ~180-240s, multi-chapter deep breakdown)

Enforces:
- 0-2s high-contrast shock hook (zero filler phrases)
- Seamless Part-2 continuity hook when `topic.get("is_part2_followup")` is True
- Primary keyword spoken within first 15s (VSEO)
- Visual beat durations strictly <= 2.5s
- Story-specific concrete analogies, physical scale twists, and seamless loops
  across every single topic (never generic placeholder sentences).
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict, List, Optional, Tuple

from core.config import get_logger, load_prompt
from core.llm_client import ZeroCostLLMClient

logger = get_logger("script_engine")

SHORTS_MIN_WORDS = 68
SHORTS_MAX_WORDS = 94
SHORTS_TARGET_WORDS = 82

PART2_CONTINUITY_HOOKS = (
    ("Part two goes even deeper. ", False),
    ("Since you loved our last breakdown, ", True),
)

PROPER_OPENING_WORDS = {
    "NASA", "ASML", "GPS", "DNA", "DNS", "EUV", "AI", "US", "UK", "Wall", "Soviet",
    "Abraham", "Einstein", "Albert", "Psychologist", "Japanese", "United", "Title",
    "Congress", "Ariane", "Kola", "Point", "Mount", "Pacific", "Atlantic", "Las",
    "Netflix", "Mars", "Venus", "Mercury", "Earth", "Saturn", "Jupiter", "Pluto",
    "Psyche", "Titanic", "I",
}

BANNED_SLOP_PHRASES = (
    "in today's video",
    "welcome back",
    "hey guys",
    "mind-blowing",
    "buckle up",
    "let's dive in",
    "in conclusion",
    "don't forget to like",
    "delve into",
    "tapestry",
)

# Bespoke story arcs for our core viral topics so 0-key runs still read like human-written Vox scripts
TOPIC_STORY_ARCS: Dict[str, List[str]] = {
    "subsea-cables-99-percent-internet": [
        "Ninety nine percent of global internet traffic does not travel through satellites in space.",
        "It fires through undersea fiber cables on the ocean floor thinner than a garden hose.",
        "At the bottom of the ocean, the active fiber core measures just seventeen millimeters across.",
        "Yet over one point four million kilometers of these glass threads wrap the planet.",
        "Every single day, ten trillion dollars of financial transfers pulse through them at light speed.",
        "Satellites handle less than one percent of world data because orbital latency is too slow.",
        "Inside each cable, hair-thin glass fibers carry laser pulses amplified every eighty kilometers.",
        "In shallow coastal waters, a single dragging ship anchor can sever an entire country's bandwidth.",
        "Globally, more than one hundred cable breaks happen every year without the public noticing.",
        "A fleet of specialized repair ships works around the clock hauling broken lines from the abyss.",
        "Just three coastal choke points control the majority of traffic between Europe, Asia, and America.",
        "If those narrow corridors went dark simultaneously, global banking and cloud networks would freeze.",
        "What we call the cloud is actually sitting in freezing mud on the ocean floor.",
        "Which is why the modern world hangs by a thread when you realize that—",
    ],
    "euv-lithography-hardest-machine": [
        "One single company in the Netherlands builds the machine that controls the modern world.",
        "ASML's EUV lithography machine costs three hundred and eighty million dollars apiece.",
        "Without it, nobody can manufacture the microchips inside modern phones or artificial intelligence.",
        "Shipping just one machine requires forty freight containers and three Boeing cargo jets.",
        "Inside a vacuum chamber, it drops molten tin droplets fifty thousand times every single second.",
        "A high-power laser blasts each falling droplet twice to vaporize it into extreme ultraviolet plasma.",
        "That plasma flashes at two hundred and twenty thousand degrees, forty times hotter than the sun.",
        "The light is so easily absorbed by air that it must bounce off the flattest mirrors ever polished.",
        "If one mirror were scaled to the size of Germany, its highest bump would be under one millimeter.",
        "That focused beam etches billions of transistor pathways narrower than a human virus.",
        "Not even the wealthiest tech giants on Earth have been able to replicate this supply chain.",
        "Every breakthrough in global computing depends on this one cleanroom bottleneck.",
        "Which makes the entire digital economy fragile the moment you see why—",
    ],
    "mariana-trench-pressure-scale": [
        "Drop a steel ball into the Pacific and it takes over an hour to hit Challenger Deep.",
        "The crushing pressure inside the Mariana Trench is far more hostile than outer space.",
        "At ten thousand nine hundred and eighty four meters down, sunlight vanished ten kilometers ago.",
        "If you placed Mount Everest on the trench floor, its peak would still sit two kilometers underwater.",
        "Down here, the ocean crushes every square inch with one thousand and eighty six atmospheres.",
        "That feels like fifty jumbo jets stacked directly on top of your thumb.",
        "The pressure is so extreme that water itself compresses and becomes nearly five percent denser.",
        "Air pockets inside a human body would collapse instantly under eight tons per square inch.",
        "More astronauts have walked on the surface of the Moon than have descended into this abyss.",
        "Yet living creatures with gel-like bones still glide silently across the freezing pitch-black floor.",
        "Even bizarre: researchers found plastic bags resting at the very bottom of the trench.",
        "That impossible depth only makes sense when you picture what happens the moment you—",
    ],
    "decoy-effect-pricing-trap": [
        "The medium popcorn at the cinema was never designed for anyone to actually buy it.",
        "Behavioral economists call it the decoy effect, and almost every pricing menu uses it on you.",
        "Give customers just two choices: a small for three dollars or a large for seven dollars.",
        "In controlled experiments, sixty eight percent of buyers rationally pick the small.",
        "Wait what happens when marketers insert a useless medium priced at six dollars and fifty cents.",
        "Suddenly the seven dollar large looks like an irresistible bargain for fifty cents more.",
        "In seconds, eighty four percent of people switch to the most expensive option.",
        "Nothing about the large product improved, yet sales jumped by fifty two percentage points.",
        "Your brain hates calculating absolute value, so it hunts for an easy local comparison.",
        "Tech companies use the exact same three-tier trap on storage plans and software subscriptions.",
        "The middle tier exists solely as a psychological decoy to steer you upward.",
        "Once you spot that fake anchor, you notice how every menu is rigged before you realize why—",
    ],
    "gps-relativity-drift-system": [
        "Without Albert Einstein's equations, your phone's GPS map would fail within two minutes.",
        "General relativity actually warps time for GPS satellites twenty thousand kilometers above your head.",
        "Each navigation satellite screams around Earth at fourteen thousand kilometers per hour.",
        "Because of high orbital speed, special relativity slows the satellite's atomic clock by seven microseconds daily.",
        "At the same time, weaker gravity high above Earth speeds that clock up by forty five microseconds.",
        "Combine both effects and orbital time runs thirty eight microseconds faster every single day.",
        "Thirty eight millionths of a second sounds completely harmless to human senses.",
        "Yet radio signals travel at the speed of light, where one microsecond equals three hundred meters.",
        "Left uncorrected, every GPS pin on Earth would drift by eleven point four kilometers every day.",
        "Within a week, delivery routes, aviation systems, and financial time-stamps would collapse.",
        "Engineers had to deliberately detune satellite atomic clocks before launch just to match Earth time.",
        "Relativity is not abstract theory—it runs silently inside your pocket every time you see why—",
    ],
    "all-world-gold-one-cube-scale": [
        "Melt down every ring, coin, and central bank vault bar ever mined in human history.",
        "All the gold ever mined on Earth fits inside a single twenty two meter cube.",
        "Six thousand years of empires, wars, and deep-earth mining wouldn't even fill an Olympic stadium.",
        "That entire two hundred and twelve thousand ton cube could sit comfortably inside a tennis court.",
        "Gold is so ridiculously dense at nineteen point three grams per cubic centimeter that volume deceives you.",
        "One cubic meter of solid gold weighs more than nineteen metric tons.",
        "At current market prices, that single twenty two meter cube is worth sixteen trillion dollars.",
        "Every gold ETF, sovereign reserve, and jewelry vault on Earth is fighting over slices of that one box.",
        "Even more shocking: fifty percent of all that gold was mined in just the last seventy years.",
        "When you see how physically tiny humanity's ultimate store of value really is, you realize why—",
    ],
    "container-shipping-hidden-economy": [
        "Ninety percent of everything in your room arrived inside the exact same steel rectangle.",
        "Standardized shipping containers quietly slashed global ocean trade costs by ninety seven percent.",
        "Before nineteen fifty six, loading a cargo ship by hand cost nearly six dollars per ton.",
        "Standardizing one corrugated box dropped that cost to pennies and rewired global manufacturing.",
        "Today a single ultra-large vessel carries twenty four thousand containers stacked like city blocks.",
        "Unloaded end to end, one ship's cargo stretches for one hundred and forty six kilometers.",
        "Fourteen trillion dollars of goods flow across invisible ocean highways every year.",
        "Yet the entire system squeezes through narrow maritime choke points like the Suez and Panama canals.",
        "Block just one canal for six days and ten billion dollars of daily trade grinds to a halt.",
        "The modern economy runs on floating steel warehouses that nobody notices until you see why—",
    ],
    "compound-penny-vs-million-trap": [
        "Take one million dollars in cash right now, or a single penny doubled every day for thirty days.",
        "Doubling a penny for thirty days exposes how badly human brains misjudge exponential math.",
        "By day ten, your doubled penny is worth a pathetic five dollars and twelve cents.",
        "Even on day twenty, two thirds of the way through the month, you only have five thousand dollars.",
        "Almost everyone panics here thinking the million dollar briefcase was the smarter choice.",
        "Then the hockey-stick explosion of exponential doubling suddenly Ignites.",
        "Day twenty five crosses three hundred and thirty five thousand dollars.",
        "Day twenty eight breaks one point three four million dollars, passing the cash offer.",
        "By day thirty, that single one-cent coin compounds to five million three hundred and sixty eight thousand dollars.",
        "Over seventy five percent of the total wealth materializes in the final seventy two hours.",
        "Our linear brains always quit right before the vertical part of the curve, which is why—",
    ],
    "global-debt-vs-physical-cash": [
        "Ninety two percent of all the money in the world does not physically exist.",
        "The gap between physical cash and digital money supply is modern banking's biggest illusion.",
        "Add up every paper banknote and metal coin on Earth and you get roughly nine trillion dollars.",
        "Now zoom out to the broad global money supply sitting inside digital bank ledgers.",
        "That number towers past one hundred and eight trillion dollars.",
        "Whenever a commercial bank issues a mortgage or loan, it types new digital deposits into existence.",
        "Only eight percent of global purchasing power is backed by physical paper you can hold.",
        "Above that sits a derivatives market valued at over six hundred and sixty trillion dollars.",
        "If even ten percent of account holders demanded paper cash on the same morning, ATMs would empty in hours.",
        "The entire financial system runs on synchronized digital trust, which explains why—",
    ],
    "airline-zero-margin-business-model": [
        "Major airlines lose money flying planes and make billions operating as unregulated banks.",
        "Selling loyalty points to giant banks completely flipped the airline business model.",
        "After fuel, crew, maintenance, and airport fees, an airline nets barely six dollars per passenger.",
        "One storm or fuel spike wipes out an entire quarter of ticket profits overnight.",
        "Now look at the frequent flyer mileage programs attached to those exact same airlines.",
        "Airlines pre-sell billions of loyalty points directly to giant credit card banks for cash.",
        "Wall Street valued the top airline loyalty programs higher than the airlines themselves.",
        "Passengers spend billions on co-branded cards chasing free seats that cost the airline almost nothing.",
        "The aircraft in the sky are essentially flying billboards for a twenty five billion dollar points bank.",
        "Once you follow where the real profit comes from, you never look at a boarding pass the same way when—",
    ],
    "transistor-scale-vs-red-blood-cell": [
        "Your phone processor packs over one hundred billion physical switches inside the size of a fingernail.",
        "Shrinking a transistor down to two nanometers pushes engineering straight to atomic physics.",
        "A single human red blood cell measures seven thousand five hundred nanometers wide.",
        "A modern silicon transistor gate measures just two nanometers across.",
        "That means the gap controlling electrical current is barely ten silicon atoms wide.",
        "Each microscopic switch flips on and off five billion times every single second.",
        "At ten atoms thick, electrons start leaking right through solid barriers via quantum tunneling.",
        "Chipmakers now have to stack nanowires vertically in three dimensions just to stop quantum leaks.",
        "Inside your pocket sits an atomic-scale city more complex than any street grid on Earth.",
        "Which makes it almost unbelievable when you zoom back in and realize that—",
    ],
    "power-grid-50hz-real-time-balance": [
        "The electrical grid is the largest machine ever built, yet it stores almost zero electricity.",
        "Keeping the power grid frequency balanced requires supply and demand to match every millisecond.",
        "Across entire continents, giant spinning turbines lock together at fifty or sixty cycles per second.",
        "When millions of homes flip on air conditioners, physical resistance actually slows those turbines down.",
        "If grid frequency drops by even one percent, transformers overheat and trip offline.",
        "Automated breakers disconnect cities in seconds to save the hardware from melting.",
        "Unlike water or gas networks, global grids hold less than two percent battery buffer.",
        "Every watt lighting your screen right now was generated a fraction of a second ago.",
        "One nine-second frequency cascade can plunge tens of millions of people into total darkness.",
        "Civilization balances on a real-time electromagnetic tightrope every second you forget why—",
    ],
    "dns-root-servers-internet-phonebook": [
        "Thirteen logical addresses quietly direct every single click on the global internet.",
        "These thirteen DNS root servers act as the master phonebook controlling the entire web.",
        "Whenever you type a website name, your device has no idea where that server physically lives.",
        "In under twenty five milliseconds, it queries a hierarchy anchored by thirteen root authorities labeled A through M.",
        "Those thirteen roots are mirrored across more than eighteen hundred secure anycast nodes worldwide.",
        "To prevent hackers from hijacking the phonebook, the master cryptographic root is locked by physical smartcards.",
        "Fourteen trusted officers from different countries hold the physical keys to reboot the security Ceremony.",
        "Every day this invisible layer resolves hundreds of billions of lookups without a pause.",
        "If the root directory ever corrupted, every domain name on Earth would vanish at once.",
        "The entire web relies on a hidden trust ceremony that starts the instant you notice how—",
    ],
    "high-frequency-trading-microsecond-race": [
        "Wall Street firms spent three hundred million dollars blasting through mountains to save three milliseconds.",
        "In high frequency trading, the speed of light itself is the final bottleneck.",
        "A human eye blink takes three hundred milliseconds from start to finish.",
        "In that single blink, algorithmic servers execute thousands of cross-market stock orders.",
        "Trading firms realized glass fiber cables slow light down by thirty one percent compared to open air.",
        "So they built chains of line-of-sight microwave towers straight from Chicago to New Jersey.",
        "Inside stock exchange data centers, fairness rules force every server to use the exact same cable length.",
        "Engineers coil extra fiber loops inside cabinets so no computer sits three meters closer to the matching engine.",
        "At light speed, three meters of wire equals a ten nanosecond advantage worth millions.",
        "Global markets now move at relativistic physics limits before a human trader even sees why—",
    ],
    "survivorship-bias-ww2-planes": [
        "When warplanes returned covered in bullet holes, generals ordered extra armor on the most damaged wings.",
        "One mathematician stopped them, uncovering survivorship bias in returning airplanes and saving thousands of lives.",
        "Abraham Wald mapped every strike across returning bombers: wings and tails were riddled with holes.",
        "The cockpit and engines came back almost completely untouched.",
        "The military assumed the wings needed reinforcement because that was where all the hits appeared.",
        "Wald pointed out the chilling truth: the sample only included planes that survived the trip home.",
        "Where were the airplanes with bullet holes in the engines and cockpit?",
        "They were at the bottom of the ocean and never made it back to be counted.",
        "The empty, undamaged spots on the diagram showed where a single hit was instantly fatal.",
        "We make the exact same error every day studying only visible winners while ignoring silent failures.",
        "What is missing from your data matters far more than what you see, which is why—",
    ],
    "supermarket-architecture-psychological-maze": [
        "No supermarket in the world puts milk, eggs, or bread near the front entrance.",
        "Supermarket layouts are deliberately rigged with psychology tricks to double how long you walk.",
        "Every store opens with a decompression zone of bright flowers and warm bakery scents.",
        "Fresh bread smell triggers salivary glands, making shoppers buy significantly more food on impulse.",
        "Daily essentials like dairy are locked in the farthest back corner of the building.",
        "To grab a two dollar carton of milk, you must march past thousands of high-margin temptations.",
        "On the shelves, brands pay slotting fees for eye-level placement where sales jump thirty five percent.",
        "Even the floor tiles and slow-tempo background music are calibrated to slow your walking pace.",
        "Shoppers moving slower spend twenty nine percent more money before reaching the checkout lane.",
        "Forty percent of the average grocery basket was never on the shopping list, which happens the moment—",
    ],
    "variable-reward-slot-machine-phone": [
        "The pull-to-refresh gesture on your phone was modeled directly on a Las Vegas slot machine lever.",
        "That variable reward dopamine loop keeps billions of people scrolling for hours without noticing.",
        "Neuroscience discovered that dopamine does not peak when you receive a guaranteed reward.",
        "Dopamine spikes twice as high when a reward is fifty percent uncertain.",
        "If every scroll showed something amazing, your brain would habituate and get bored in minutes.",
        "Instead, algorithmic feeds mix boring posts with occasional viral hits on a random schedule.",
        "Every thumb swipe becomes a miniature slot pull asking: what if the next card is incredible?",
        "The average person now checks their screen one hundred and forty four times a day.",
        "At four point six hours daily, that adds up to over eleven full years of waking life.",
        "Your attention is trapped inside a variable-ratio casino loop every time you forget why—",
    ],
    "anchoring-bias-invisible-price-hack": [
        "Spin a rigged wheel that lands on sixty five, and people suddenly overpay for everything in the room.",
        "Kahneman and Tversky's famous anchoring bias experiment exposed a permanent glitch in human judgment.",
        "Before estimating a number, your brain grabs the very first figure it sees as a starting anchor.",
        "Even when subjects knew the wheel was random, high anchors pulled their estimates up by eighty percent.",
        "In courtroom trials, experienced judges given a high random dice roll handed out sentences eight months longer.",
        "Retailers weaponize this daily by placing a three thousand dollar watch next to a four hundred dollar one.",
        "Nobody needs to buy the three thousand dollar watch—its only job is to make four hundred feel cheap.",
        "A crossed-out nine hundred and ninety nine price tag rewires your sense of value in zero point four seconds.",
        "You never evaluate price in a vacuum; you only measure distance from the first anchor you saw, which is why—",
    ],
    "zeigarnik-unfinished-loop-memory": [
        "Waiters in nineteen twenties Vienna could memorize twelve complex table orders without writing a word.",
        "Yet the second the bill was paid, their brains deleted the entire order instantly.",
        "Psychologists call it the Zeigarnik effect: unfinished tasks hijack your working memory far more than finished ones.",
        "Psychologist Bluma Zeigarnik proved that interrupted tasks are remembered ninety percent better than completed ones.",
        "An unfinished task creates cognitive tension that keeps a background thread running in your brain.",
        "The moment the task closes, your mind purges the buffer to save energy.",
        "Streaming platforms weaponize this by cutting episodes at peak tension thirty seconds before resolution.",
        "Your brain treats the cliffhanger as an unfinished survival task and auto-plays the next episode.",
        "Even earworm songs stuck in your head are usually incomplete chorus fragments.",
        "The fastest way to quiet an obsessive thought is to close the open loop, which explains why—",
    ],
    "neutron-star-teaspoon-weight-scale": [
        "Scoop up one single teaspoon of a neutron star and it weighs one billion metric tons.",
        "That insane neutron star weight is the closest physical matter ever gets to a black hole.",
        "When a giant star explodes, gravity crushes a core heavier than our Sun into a sphere twenty kilometers wide.",
        "An entire solar mass packs inside the footprint of a single city.",
        "Atoms normally consist of ninety nine point nine nine nine percent empty space between nucleus and electrons.",
        "Inside a neutron star, gravity squeezes electrons straight into protons, erasing that empty space completely.",
        "If you removed the empty atomic space from all eight billion humans on Earth, our species would fit in a sugar cube.",
        "That single sugar cube of humanity would still weigh four hundred million tons.",
        "On a neutron star's surface, gravity is two hundred billion times stronger than Earth's.",
        "Some spin at seven hundred and sixteen revolutions per second without tearing apart, which shows why—",
    ],
    "human-dna-length-to-pluto-scale": [
        "Every microscopic cell in your body holds two full meters of tightly coiled genetic code.",
        "Unwind all the DNA inside a human body and its length dwarfs the entire solar system.",
        "A single cell nucleus is just six micrometers wide, thinner than a spider silk strand.",
        "Inside that tiny sphere, two meters of DNA folds without tangling using molecular spool proteins.",
        "Now multiply those two meters across all thirty seven trillion cells in an adult human body.",
        "Stretched end to end, your personal DNA forms a thread sixty seven billion miles long.",
        "That single molecular line reaches from Earth to the Sun and back three hundred and sixty times.",
        "Or it stretches all the way to Pluto and back seventeen complete round trips.",
        "You are walking around with an interplanetary length of digital code folded inside you right now.",
        "Which completely transforms how you picture microscopic biology the instant you remember that—",
    ],
    "earth-moon-gap-fits-all-planets": [
        "Every single school textbook drawing of the Earth and Moon lied to your eyes about scale.",
        "Every planet in our solar system fits right between the Earth and the Moon with room to spare.",
        "Look at the actual numbers: average lunar distance measures three hundred and eighty four thousand four hundred kilometers.",
        "Now line up Mercury, Venus, Mars, Jupiter, Saturn, Uranus, and Neptune edge to edge in space.",
        "Even with Jupiter's massive one hundred and thirty nine thousand kilometer equator, the sum is three hundred and eighty thousand kilometers.",
        "Every planet in our solar system slots cleanly into the empty gap between Earth and the Moon.",
        "Classroom diagrams shrink that gap by ten times just so both spheres remain visible on one page.",
        "From Apollo spacecraft windows, Earth looked like a tiny glass marble suspended in an endless black void.",
        "Light itself takes one point two eight seconds just to cross from the Moon to your eyes.",
        "Space is so much emptier than our drawings allow us to picture, which is why—",
    ],
    "point-nemo-closest-humans-in-space": [
        "There is a spot in the South Pacific where the closest humans to you are astronauts in orbit.",
        "Above Point Nemo, the ISS space station passes just four hundred and eight kilometers overhead.",
        "Meanwhile, the nearest inhabited island on Earth sits two thousand six hundred and eighty eight kilometers away.",
        "You are literally six times closer to astronauts in space than to anyone walking on dry land.",
        "Ocean currents rotating around this zone block nutrient flow, creating an underwater biological desert.",
        "No commercial shipping lanes or passenger flights ever cross these empty coordinates.",
        "Because it is so isolated, space agencies use Point Nemo as Earth's official spacecraft graveyard.",
        "Over two hundred and sixty decommissioned satellites and space stations lie sunken four kilometers below.",
        "When the International Space Station retires, it will plunge into this exact same abyss.",
        "The loneliest place on Earth looks straight up at orbit, which makes you realize why—",
    ],
    # ===================== V4 NATIVE-ENGLISH VIRAL 30-SECOND TENSION ARCS =====================
    "asteroid-psyche-10-quintillion-gold": [
        "NASA is racing straight toward a single asteroid worth ten quintillion dollars.",
        "Named 16 Psyche, this metallic giant spans two hundred and twenty six kilometers of solid iron, nickel, and gold.",
        "For perspective, the entire global economy of planet Earth is only one hundred and five trillion dollars.",
        "Psyche is worth nearly one hundred thousand times more than every company and bank on Earth combined.",
        "Split evenly, that comes out to one point two billion dollars for every human alive.",
        "Here is the brutal twist nobody mentions: bringing it back would not make you rich.",
        "Flooding Earth with cosmic metal would crash gold and iron prices straight to zero overnight.",
        "Would mining it save humanity or wreck the economy? Drop your call below and subscribe for tomorrow's scale—",
    ],
    "titan-implosion-20-milliseconds": [
        "At four thousand meters underwater, you would be gone before your brain even knew anything went wrong.",
        "During a deep ocean implosion, water moves faster than human nerves can warn your brain.",
        "At Titanic depth, the Atlantic crushes every square inch with three hundred and seventy five atmospheres.",
        "That is like balancing the entire Empire State Building directly on top of one small car.",
        "The instant a carbon hull cracks down there, water slams inward faster than sound.",
        "The entire cabin collapses completely in just twenty milliseconds.",
        "Meanwhile, a human brain needs one hundred and fifty milliseconds just to register pain.",
        "You literally cannot feel it happen. Would you ever dive down there? Comment below—",
    ],
    "airplane-window-tiny-hole-secret": [
        "Look closely on your next flight, and you will spot a tiny pin-hole drilled into every airplane window.",
        "That microscopic bleed valve is the only thing keeping your window from shattering mid-air.",
        "At eleven thousand meters up, outside air drops to minus fifty six degrees with almost zero pressure.",
        "Inside the cabin, pressurized air pushes outward with tons of force trying to burst into the sky.",
        "Every window actually uses three separate acrylic panes, not one.",
        "That tiny one point five millimeter hole routes cabin pressure safely onto the thick outer pane.",
        "The middle pane stays completely untouched as an emergency shield if the outside ever cracks.",
        "Without that single one point five millimeter hole, every cabin window would carry fatal structural stress.",
    ],
    "how-fast-you-move-sitting-still": [
        "You think you are sitting still right now, yet you are flying at two point one million kilometers an hour.",
        "To see how fast you really move through space, stack four invisible speeds together.",
        "First, Earth spins you around its equator at one thousand six hundred and seventy kilometers an hour.",
        "At the same time, Earth rockets around the Sun at one hundred and seven thousand kilometers an hour.",
        "Our solar system drags you around the Milky Way at eight hundred and twenty eight thousand kilometers an hour.",
        "And our entire galaxy is hurtling across the universe at over two million kilometers an hour.",
        "You feel zero wind only because the air and gravity travel at that exact speed with you.",
        "In the thirty seconds you watched this, you flew seventeen thousand kilometers. Comment if you want what happens if Earth stops—",
    ],
    "one-grain-of-sand-space-bullet": [
        "A single flake of paint in space hits harder than a bowling ball fired at one hundred miles an hour.",
        "In low orbit, orbital velocity turns microscopic space debris into armor-piercing bullets.",
        "A high-powered rifle bullet travels around three thousand kilometers an hour.",
        "Above your head, dead rocket chips whip around Earth at twenty eight thousand kilometers an hour.",
        "At nearly ten times bullet speed, kinetic impact energy multiplies by one hundred.",
        "One paint speck weighing zero point two grams once blasted a four millimeter crater into a space shuttle window.",
        "Right now, over one hundred million tiny fragments are circling silently overhead.",
        "Will space junk trap humanity on Earth one day? Drop your call below—",
    ],
    "one-line-of-code-370m-rocket-crash": [
        "One single math bug inside a computer turned a three hundred and seventy million dollar rocket into a fireball.",
        "The Ariane 5 integer overflow remains the most expensive software crash in history.",
        "Engineers spent ten full years building Europe's newest heavy space launcher.",
        "Thirty seven seconds after liftoff, the computer tried to squeeze a sixty four bit speed number into a sixteen bit box.",
        "That box could only hold up to thirty two thousand seven hundred and sixty seven.",
        "The number overflowed, crashed both computers, and slammed the rocket sideways at full thrust.",
        "Aerodynamic forces snapped the vehicle apart and triggered instant self-destruct.",
        "Would you trust pure AI to write rocket code? Comment yes or never below—",
    ],
    "traffic-jam-phantom-wave-1-brake": [
        "Most highway traffic jams have zero accidents, zero construction, and zero lane closures.",
        "A phantom traffic jam starts from literally one driver tapping the brakes for a single second.",
        "Japanese physicists proved it by placing twenty two drivers on a completely empty circular track.",
        "Every driver was told to cruise smoothly at the exact same steady speed.",
        "Within just forty seconds, one tiny hesitation triggered a chain reaction behind it.",
        "Because human reaction takes one point two seconds, every car behind braked slightly harder.",
        "Soon cars hit a dead stop, sending a backward traffic wave rolling down the road at twenty kilometers an hour.",
        "Who causes more traffic: tailgaters or slow left-lane drivers? Drop your vote below—",
    ],
    "casino-no-clocks-psychological-trap": [
        "Walk through a billion dollar Las Vegas casino and try to find a single wall clock or window.",
        "Hiding clocks and windows is one of the smartest psychological traps ever engineered.",
        "Without sunlight or time cues, your brain loses track of how many hours have vanished.",
        "Studies show removing time cues stretches average gambling sessions by over forty two percent.",
        "Notice the carpets too: those wild neon patterns are ugly on purpose so your eyes stay locked up on glowing machines.",
        "Even the exits hide behind curving maze aisles that route you past twenty extra tables just to find a restroom.",
        "Every inch of the building protects a two to fifteen percent house edge.",
        "Ever walked indoors for an hour and left four hours later? Comment below—",
    ],
    "you-never-actually-touch-anything": [
        "Strictly according to physics, you have never actually touched anything or anyone in your life.",
        "Because of atomic repulsion, your body is hovering microscopically above your chair right now.",
        "Every atom in your body is ninety nine point nine nine nine nine percent empty space.",
        "Surrounding every atom is a cloud of negatively charged electrons.",
        "When your finger presses your phone screen, the electrons on both surfaces repel with staggering electromagnetic force.",
        "You stop hovering roughly one ten-billionth of a meter away without ever making true physical contact.",
        "What your brain feels as solid touch is just invisible force fields pushing back at light speed.",
        "Does that blow your mind or sound impossible? Drop your reaction below—",
    ],
    "trillion-dollar-platinum-coin-loophole": [
        "Buried inside US federal law is a real loophole that lets one person mint a one trillion dollar coin overnight.",
        "This platinum coin loophole sits inside Title thirty one, Section fifty one twelve of the US Code.",
        "Congress capped the face value of gold, silver, and copper coins, but forgot to cap platinum.",
        "On paper, the Treasury can stamp a one-ounce coin worth one thousand dollars with a one trillion dollar face value.",
        "Then they simply walk it across the street and deposit it into the Federal Reserve.",
        "Instantly, the government creates a one billion times markup without borrowing a single extra dollar.",
        "Economists still argue whether minting it would trigger chaos or change nothing at all.",
        "Smart emergency backup or instant hyperinflation disaster? Comment your call below—",
    ],
    "kola-superdeep-borehole-limit": [
        "Soviet scientists drilled straight down into Earth for twenty years, then suddenly had to stop forever.",
        "Russia's Kola Superdeep Borehole reached twelve point two kilometers down before physics melted their drills.",
        "That sounds impossibly deep, yet it barely scratched zero point two percent of Earth's radius.",
        "Picture Earth like an apple: humanity has never even pierced through the outer skin.",
        "Down at twelve kilometers, temperatures surged to one hundred and eighty degrees Celsius, double every prediction.",
        "Under that intense heat and pressure, solid granite stopped cracking and flowed like melted plastic.",
        "Every time engineers pulled the drill bit up, the hole simply oozed shut again.",
        "Will humans walk on Mars before we ever reach Earth's mantle? Drop your bet below—",
    ],
    "cargo-ship-250k-tons-float-physics": [
        "Drop a tiny steel nail in the ocean and it sinks, yet a massive steel cargo ship floats.",
        "Solid steel is nearly eight times denser than seawater, so gravity should drag it straight down.",
        "Stretch four hundred meters of that steel into a giant hollow shell, and everything flips.",
        "Over eighty five percent of a container ship's massive hull is trapped empty air.",
        "Its average density drops below seawater, so displaced ocean water pushes back upward harder.",
        "Trapping an entire ocean of air changes buoyancy completely, explaining why you can",
    ],
    "slot-machine-near-miss-brain-hack": [
        "When two jackpots line up and the third symbol misses by one millimeter, your brain does something bizarre.",
        "It is called the slot machine near-miss effect, and it hacks your dopamine into celebrating a loss.",
        "Brain scans show an almost-win fires the exact same reward circuit as actually hitting the payout.",
        "Even though you won zero dollars, dopamine surges and whispers that you are getting closer.",
        "Designers mathematically weight reels to produce near misses up to twelve times more often than pure chance.",
        "Experiments prove that one visual illusion keeps players spinning thirty three percent longer.",
        "And today, mobile loot boxes and swipe feeds use that exact same reward loop.",
        "Should near-miss algorithms in games be banned by law? Comment yes or no below—",
    ],
    "gold-never-rusts-5000-years": [
        "Pull an iron ship up from the ocean after a century and it crumbles into orange dust.",
        "Yet the secret to why gold never rusts comes straight from Einstein's theory of relativity.",
        "Gold packs seventy nine heavy protons tightly inside its atomic core.",
        "That massive pull whips gold's inner electrons around at fifty eight percent of the speed of light.",
        "Because of relativity, those speeding electrons grow heavier and pull the outer shells tightly inward.",
        "Oxygen atoms simply cannot steal an electron to create rust, leaving five thousand year old gold spotless.",
        "Without relativity, gold would actually look dull silver, just like ordinary aluminum.",
        "Next fifty years: would you rather hold gold or Bitcoin? Drop your pick below—",
    ],
    "lithium-battery-thermal-runaway-chain": [
        "Right inside your pocket, only a plastic film thinner than a human hair stops a one thousand degree fire.",
        "When a lithium battery enters thermal runaway, water cannot even put the chain reaction out.",
        "A human hair measures seventy microns thick, while the safety separator inside a battery is just twenty microns.",
        "If a drop or microscopic metal spike pierces that paper-thin barrier, energy shorts out instantly.",
        "Within three seconds, internal heat spikes past two hundred degrees and cracks open the chemical cathode.",
        "Here is the terrifying twist: that breakdown releases pure oxygen right inside the sealed cell.",
        "Because the battery manufactures its own oxygen, it keeps burning even underwater.",
        "Be honest: do you sleep with your phone charging under your pillow? Comment below—",
    ],
    "survive-on-every-planet-seconds": [
        "Step outside on Mars without a spacesuit and you get ninety seconds, step on Venus and you get under one.",
        "Seeing how long a human survives on each planet exposes how fragile Earth's bubble really is.",
        "On Mercury, facing the sun roasts you at four hundred and thirty degrees while shadow freezes you instantly.",
        "On Mars, near-zero pressure boils moisture off your tongue before oxygen runs out in ninety seconds.",
        "Now drop down to Venus, Earth's supposed twin planet.",
        "Its thick carbon atmosphere blasts you with four hundred and sixty five degrees, hot enough to melt lead.",
        "At that same instant, ninety two atmospheres of crushing pressure flatten everything in under one second.",
        "If offered a free one-way ticket to colonize Mars, would you go? Comment yes or no below—",
    ],
    # ===================== VELUM V7.1 PHYSICAL MECHANISM STORY ARCS (ZERO OUTRO DROP-OFF) =====================
    "elevator-freefall-wedge-brake": [
        "Even if someone cut every steel cable on a modern elevator, it still physically could not free-fall.",
        "Every elevator car hangs from up to eight braided steel ropes, and any single cable alone holds the entire cab.",
        "Here is what actually stops a falling elevator: an overhead mechanical wheel called an overspeed governor.",
        "The instant the cab drops fifteen percent too fast, centrifugal weights inside that wheel snap outward.",
        "That trips a mechanical rod underneath the floor, slamming two hardened steel wedges straight into the shaft rails.",
        "The heavier the falling car, the harder those wedges bite, locking it dead in zero point one two seconds with zero electricity.",
    ],
    "sr71-blackbird-fuel-leak-mach3": [
        "The fastest jet ever built sat on the runway dripping jet fuel straight onto the concrete on purpose.",
        "Engineers could not bolt the SR-71 Blackbird's titanium body panels tightly together on the ground.",
        "Once it blasted past Mach three point two, rushing air heated its metal skin to three hundred and fifteen degrees.",
        "Under that extreme heat, the entire fuselage stretched nearly eight centimeters longer in mid-air.",
        "If the panels had been sealed tight at takeoff, thermal expansion would have buckled and ripped the jet apart.",
        "So it leaked cold on the runway until supersonic friction expanded the titanium and sealed every tank tight.",
    ],
    "train-wheels-cone-steering-trick": [
        "A ten thousand ton freight train turns smoothly around curved tracks without a steering wheel or differential.",
        "Look closely at a steel train wheel and you will notice it is not flat — it is subtly shaped like a cone.",
        "Both wheels are locked solidly onto one rigid steel axle, forcing them to spin at the exact same speed.",
        "When the track curves, the axle shifts slightly outward so the outer wheel rides on its wider conical diameter.",
        "Because a wider circle covers more distance per rotation, the outer wheel automatically pulls ahead around the bend.",
        "The inner metal flange barely touches the rail in normal turns — pure cone geometry steers the entire train.",
    ],
    "volcano-trash-drop-explosion": [
        "Drop one small bag of trash into a volcano, and the entire lava lake violently erupts.",
        "Scientists proved what happens when you throw thirty kilograms of waste onto eleven hundred degree lava.",
        "The heavy bundle punches straight through the dark cooled crust into liquid basalt below.",
        "Trapped moisture flashes instantly into steam, expanding sixteen hundred times in one split second.",
        "That underground shockwave blasts a violent fountain of glowing molten rock straight skyward.",
        "That chain reaction is the exact reason geologists warn you never to",
    ],
    "bridge-metal-expansion-teeth": [
        "Drive across any major bridge and those giant metal teeth are stopping it from snapping in half.",
        "Steel bridges have these interlocking gaps because summer sunlight physically stretches the road.",
        "Between a freezing night and forty five degree heat, a one kilometer deck grows forty centimeters.",
        "Without room to expand, thousands of tons of pressure would buckle the highway upward.",
        "Instead, those steel fingers slide tightly shut in July and pull apart in January.",
        "Every hidden metallic clunk absorbs massive thermal force whenever you",
    ],
    "nuclear-submarine-25-years-underwater": [
        "Even a three billion dollar nuclear submarine running for twenty five years is stopped by one absurd limit.",
        "Its sealed nuclear reactor core stays underwater for decades without surfacing for fuel even once.",
        "Onboard evaporators distill endless fresh drinking water straight out of salty ocean water.",
        "Electrolysis machines even split seawater molecules directly into an infinite supply of oxygen.",
        "So what forces this unstoppable machine back to port every three months?",
        "Its pantry runs out of crew food in ninety days, proving why",
    ],
    "deep-sea-diver-pure-oxygen-toxic": [
        "Breathe pure oxygen just six meters underwater, and it turns into a deadly brain poison.",
        "That is why scuba divers never breathe pure oxygen — their tanks hold ordinary twenty one percent air.",
        "As you sink deeper, crushing water pressure packs far more gas into every single breath.",
        "At just six meters down, pure oxygen crosses one point six atmospheres in your bloodstream.",
        "Past that invisible ceiling, oxygen overwhelms nerve cells and triggers sudden underwater seizures.",
        "Deep divers cut oxygen even lower with helium so they never",
    ],
    "spacesuit-vacuum-balloon-layers": [
        "Why don't spacesuits explode like giant balloons the second an astronaut steps into total vacuum?",
        "Without a hidden woven mesh, internal air pressure would balloon the suit rigid until you cannot move.",
        "With zero outside air pushing back, Earth pressure would inflate rubber seams with tons of force.",
        "First, NASA drops internal suit pressure down to zero point three atmospheres of pure oxygen.",
        "Then a woven Dacron restraint shell locks the suit's exact human shape inside fourteen thermal layers.",
        "Fourteen woven layers turn cloth into a tiny spacecraft, which is why you never",
    ],
    "dam-arch-water-pressure-curve": [
        "Look from above and you see why giant dams are curved upstream into the water.",
        "Hoover Dam bows backward against millions of tons of lake pressure.",
        "Down at two hundred twenty meters, bottom water pushes with twenty two atmospheres.",
        "So the base spans two hundred meters thick while the crest is fourteen.",
        "That arch redirects outward push sideways into solid canyon granite.",
        "Harder water pushes, tighter the concrete locks — just",
    ],
    "bulletproof-glass-polycarbonate-layers": [
        "Bulletproof glass isn't harder than steel — how bulletproof glass stops bullets is by shattering.",
        "Soft polycarbonate plastic sits sandwiched right between brittle glass sheets.",
        "When an eight hundred fifty meter per second round hits, outer glass crushes its tip.",
        "That flattened slug hits the flexible plastic core, which stretches instead of cracking.",
        "Stretching spreads lethal force across fourteen times more area in milliseconds.",
        "Hard glass blunts it, soft plastic catches it, explaining why",
    ],
    "helicopter-autorotation-engine-failure": [
        "If power dies mid-air, how helicopters land when an engine fails is pure physics.",
        "The helicopter never drops like a rock thanks to autorotation.",
        "A one-way freewheel clutch instantly disconnects the dead engine from the rotor.",
        "Rising air rushes upward through flattened blades, spinning them like a maple seed.",
        "Near the ground, pulling blade pitch turns stored spin into a soft cushion.",
        "Falling air becomes emergency lift with zero fuel, proving why",
    ],
    "golf-ball-dimples-turbulence-drag": [
        "A smooth ball flies half as far — why golf balls have dimples is aerodynamic drag.",
        "Three hundred thirty six tiny craters stir up controlled turbulence on purpose.",
        "On a smooth sphere, air peels off early, leaving a giant vacuum wake behind.",
        "Dimples create a thin turbulent skin that hugs the back of the ball.",
        "Shrinking that wake doubles carry distance from one thirty yards past two sixty.",
        "Deliberate roughness slices cleaner through air, which is why",
    ],
    "car-crumple-zone-impact-physics": [
        "Old steel cars stayed intact in wrecks — why modern cars crumple in crashes saves lives.",
        "Folding metal stretches collision time around a rigid steel cabin cage.",
        "Stopping in zero point zero two seconds slams your organs with lethal eighty five G.",
        "Accordion front rails crush over zero point one two seconds — six times longer.",
        "That tiny delay slashes peak G-force on passengers by eighty percent.",
        "The front sacrifices itself so the cabin survives, proving why",
    ],
    "toilet-siphon-u-bend-trap": [
        "Under the floor, why toilets and sinks have curved pipes has zero moving parts.",
        "That S-bend traps a permanent five centimeter water plug as a gas airlock.",
        "Without standing water, toxic methane sewer gas would pour straight indoors.",
        "Flushing five liters spills over the upper crest and fills the drop pipe.",
        "Gravity triggers an airtight siphon, pulling the bowl empty until air breaks suction.",
        "Refill water immediately resets the seal, explaining how",
    ],
    # ===================== VELUM V10 PRIMAL VIRAL FULL-SCREEN CINEMA SCRIPTS =====================
    "pilots-never-eat-same-meal": [
        "Airline pilots sitting inches apart are strictly forbidden from eating the same meal.",
        "Why airline pilots never eat the same meal comes down to one terrifying mid-air disaster.",
        "In nineteen eighty two, spoiled flight food poisoned ten crew members over the Atlantic.",
        "At thirty six thousand feet, if both pilots collapse together, nobody lands the plane.",
        "So captains and co-pilots eat totally separate menus and avoid risky seafood before flying.",
        "One spoiled inflight tray in nineteen eighty two changed cockpit safety forever, proving why",
    ],
    "antimatter-62-trillion-one-gram": [
        "Forget diamonds and gold — the most expensive substance on Earth costs sixty two trillion dollars a gram.",
        "It is called antimatter, and physicists build it literally one microscopic atom at a time.",
        "Every particle collider in human history combined has created less than twenty nanograms total.",
        "Just one single gram touching regular matter would unleash a forty three kiloton explosion.",
        "That single pinch could power a rocket straight to Mars — or erase an entire city.",
        "Twenty nanograms total ever made — yet nothing on Earth costs more than",
    ],
    "space-without-helmet-15-seconds": [
        "Movies lied — you do not explode or freeze instantly in outer space without a helmet.",
        "What happens to your body in space without a helmet is far stranger according to NASA.",
        "With zero air pressure, saliva on your tongue boils immediately at normal body heat.",
        "Your skin stretches to double size, yet stays tough enough to keep your blood inside.",
        "In just fifteen seconds, vacuum rips oxygen straight out of your lungs and you black out.",
        "Ninety seconds is all the time you survive in open vacuum before",
    ],
    "airplane-seats-misaligned-windows": [
        "Ever pay extra for a window seat and stare straight at a blank plastic wall?",
        "Why airplane windows don't line up with seats has nothing to do with bad engineering.",
        "Boeing and Airbus cut fixed window spacing into the metal fuselage decades ago for wider rows.",
        "Inside the cabin, every seat bolts onto hidden sliding floor tracks like train rails.",
        "Airlines slide seats tighter from thirty five inches to twenty eight to pack twenty four extra tickets.",
        "Those greedy sliding floor rails under your shoes explain why",
    ],
    "all-humans-sugar-cube-density": [
        "Squeeze out empty atomic space, and all eight billion humans fit inside one single sugar cube.",
        "How all humans fit inside one sugar cube starts with ninety nine point nine nine percent emptiness.",
        "If an atom's nucleus were a marble on a football field, its electrons would orbit top seats.",
        "You only feel solid because invisible electric fields push back before atoms ever touch.",
        "Crush that empty space away, and humanity becomes one tiny cube weighing four hundred million tons.",
        "Every solid object you touch is ninety nine point nine nine percent empty space, which explains why",
    ],
    "deepest-hole-mariana-everest-scale": [
        "Drop Mount Everest into the deepest ocean trench, and its peak completely disappears underwater.",
        "To picture Mount Everest inside Mariana Trench depth, imagine pitch black crushing water.",
        "Everest towers eight thousand eight hundred meters high, yet Challenger Deep drops nearly eleven thousand.",
        "That leaves over two full kilometers of freezing dark ocean still sitting above the summit.",
        "Down there, water slams every square inch with over one thousand atmospheres of deadly pressure.",
        "Two full kilometers of ocean still bury Earth's tallest mountain, proving why",
    ],
    "highway-cat-eyes-secret-colors": [
        "If the glowing reflectors on a highway ever flash bright red ahead, stop your car immediately.",
        "The secret meaning of highway road reflector colors can literally save your life at night.",
        "White markers trace your lane, and yellow warns you where oncoming traffic begins.",
        "Spot a bright blue reflector in the road? That pinpoints a hidden fire hydrant for firefighters.",
        "And glowing red means you entered a highway ramp backwards straight into oncoming cars.",
        "Zero electricity powers those tiny glass eyes, yet one color shift warns you when",
    ],
    "amazon-money-per-second-scale": [
        "In the twenty seconds you watch this video, Amazon just made four hundred thousand dollars.",
        "How much money Amazon makes every second breaks human intuition — twenty thousand dollars nonstop.",
        "Every single day, over one point seven billion dollars flows across its global logistics machine.",
        "Its giant robotic warehouses ship more than one hundred eighty cardboard boxes every single second.",
        "Yet the wildest plot twist? Most of Amazon's real profit comes from cloud servers, not packages.",
        "Every three seconds another sixty thousand dollars clears, which explains how",
    ],
    "lightning-5x-hotter-than-sun": [
        "A single bolt of lightning flashes five times hotter than the blazing surface of the Sun.",
        "How lightning gets hotter than the surface of the Sun happens in thirty millionths of a second.",
        "While the Sun burns at five thousand five hundred degrees, lightning superheats air to thirty thousand.",
        "Even crazier, that blinding plasma channel is barely two centimeters wide — thinner than your thumb.",
        "That instant explosion blasts air outward faster than sound, creating the shockwave we call thunder.",
        "Over eight million lightning bolts strike Earth every single day, flashing hotter than",
    ],
    "deadliest-depth-free-dive-limit": [
        "Dive two hundred meters on one breath, and ocean pressure crushes your lungs down to fist size.",
        "How deep a human can freedive before lung compression kicks in reveals an ancient survival reflex.",
        "At two hundred fourteen meters, twenty one atmospheres of seawater squeeze chest air to one twentieth.",
        "Your heart automatically plunges to twenty beats per minute like a diving whale conserving oxygen.",
        "Blood floods into chest vessels to stiffen your ribcage so the ocean cannot collapse it.",
        "At two hundred meters down, your body awakens a million-year-old whale reflex before",
    ],
    # ===================== VELUM V11 CRYSTAL-GLASS SURVIVAL & COMMENT-WAR LOOP SCRIPTS =====================
    # Strictly ZERO "Subscribe for..." swipe-killers at the end -> pure 105%+ seamless infinite loops!
    "survival-rule-falling-elevator-lie": [
        "Jumping right before a falling elevator crashes will actually kill you faster.",
        "To survive a falling elevator, jump or lie flat has only one right answer in real physics.",
        "Falling at ninety kilometers an hour, jumping up only subtracts a tiny three kilometers an hour.",
        "Worse, you slam your skull straight into the steel ceiling right before hitting the floor.",
        "Instead, lie completely flat on your back to spread lethal impact across five times more body area.",
        "Would you actually remember to drop flat, or panic because you thought",
    ],
    "rip-current-ocean-survival-trap": [
        "Swim straight back to the beach in a rip current, and the ocean drains all your strength.",
        "Knowing how to escape a rip current for ocean survival could literally save your life this summer.",
        "An invisible channel pulls water seaward at two point five meters a second — faster than Olympic swimmers.",
        "That deadly pull causes eighty percent of all beach rescues because panicking people fight straight against it.",
        "The trick? Most rip currents are barely fifteen meters wide, so swim sideways parallel to shore instead.",
        "Within twenty seconds you glide into calm waves — remember this rule so you never",
    ],
    "billionaire-1000-dollars-every-second": [
        "Spend one thousand dollars every single second without sleeping — guess how long three hundred billion lasts.",
        "When you spend one thousand dollars every second of billionaire wealth, you burn eighty six million daily.",
        "At that insane speed, your first entire billion dollars disappears completely in just eleven days.",
        "Still think three hundred billion runs dry in a few months? Lock in your guess right now.",
        "You would spend one thousand dollars nonstop every second for nine and a half straight years.",
        "Did you guess months or years? Because human brains totally break when you",
    ],
    "titanic-vs-modern-cruise-ship-shock": [
        "Park the Titanic right beside a modern cruise ship, and it looks like a tiny toy boat.",
        "Titanic size compared to a modern cruise ship reveals how insanely giant engineering became in one century.",
        "In nineteen twelve, Titanic towered as the biggest moving object on Earth at forty six thousand tons.",
        "Today's Icon of the Seas stretches twenty stories high and weighs over five times heavier.",
        "That single floating city carries ten thousand humans with waterparks, ice rinks, and neighborhoods across open ocean.",
        "Would you sleep on deck twenty in mid-Atlantic? Because it feels unreal until you",
    ],
    "plane-door-open-midflight-impossible": [
        "Even the strongest human on Earth physically cannot open an airplane door mid-flight.",
        "People ask can you open an airplane door mid flight — and the answer is pure pressure physics.",
        "Cabin doors are shaped like giant bathtub plugs wider than the frame they lock into.",
        "At thirty six thousand feet, cabin air slams outward with eight pounds on every single square inch.",
        "Across the whole door, that invisible seal presses shut with over eleven tons of force.",
        "You would need to bench press six heavy SUVs at once — proving why",
    ],
    "nuclear-bomb-vs-hurricane-energy": [
        "Dropping a nuclear bomb straight inside a hurricane would do literally nothing to stop it.",
        "Hurricane energy compared to a nuclear bomb exposes the scariest math on planet Earth.",
        "One mature hurricane unleashes six hundred trillion watts — two hundred times the entire global power grid.",
        "Every twenty minutes, that swirling storm releases the raw energy of a full ten megaton nuke.",
        "Detonating a warhead inside would barely warm the eye while spreading radioactive fallout onto land.",
        "Nature outpowers our deadliest weapons ten thousand to one, which is why",
    ],
    "deepest-pool-60m-sunken-city-fear": [
        "Would you dive sixty meters straight down into a dark sunken city for one hundred thousand dollars?",
        "The deepest swimming pool in the world at sixty meters holds fourteen million liters of water.",
        "Most beginners feel intense panic at ten meters, yet this indoor abyss plunges twenty full stories.",
        "At the bottom sit sunken apartments, an abandoned car, and a glowing underwater arcade under seven atmospheres.",
        "It holds six Olympic pools stacked vertically — and divers must surface slowly so nitrogen doesn't boil.",
        "Comment yes or no for one hundred thousand — seriously,",
    ],
    "sleep-deprivation-72-hours-brain": [
        "Stay awake seventy two hours straight, and your brain starts dreaming with your eyes wide open.",
        "After seventy two hours with no sleep, your brain's defense system breaks down fast.",
        "At twenty four hours, reflexes match drunk driving — and by forty eight, ten-second microsleeps hijack your eyes.",
        "Hit seventy two hours, and neural waste triggers real waking hallucinations in broad daylight.",
        "Comment your longest awake streak — because your brain panics whenever you",
    ],
    "cheetah-vs-f1-car-blink-test": [
        "Before you finish one single eye blink, a Formula One car travels thirty meters completely blind.",
        "At Formula One car speed, human blink reaction pushes the body past its physical limit.",
        "Braking slams six G into your neck while demanding one hundred forty kilograms of leg force.",
        "An average driver would literally black out before clearing a single high-speed corner.",
        "Could you survive Turn One? Because most people forget that",
    ],
    "gold-inside-earth-core-knee-deep": [
        "Enough solid gold sits trapped inside Earth's core to coat the entire planet knee-deep.",
        "How much gold is inside Earth's core shocks geologists — ninety nine percent of it.",
        "When young Earth was molten, heavy gold sank three thousand kilometers straight to the center.",
        "Almost every gold ring humans wear today arrived later inside ancient asteroid impacts.",
        "Would gold drop to zero dollars tomorrow if we reached where",
    ],
    "microwave-mesh-door-faraday-cage": [
        "Your microwave door is full of holes, yet deadly radiation cannot escape through the glass.",
        "Why microwave doors have holes yet block radiation comes down to pure wave size.",
        "Microwave waves stretch twelve centimeters wide — physically unable to squeeze through one-millimeter metal holes.",
        "Meanwhile visible light waves are five hundred nanometers tiny, slipping right out to your eyes.",
        "Ninety nine point nine percent stays trapped inside, which explains how",
    ],
    "induction-stove-cold-glass-hot-pan": [
        "An induction stove boils water in seconds while an ice cube sits unmelted right beside the pot.",
        "How induction stoves boil water on cold glass uses zero glowing heat coils underneath.",
        "A copper ring flips a magnetic field twenty four thousand times a second straight into iron.",
        "Those magnetic waves force pan electrons to heat the metal directly at eighty five percent efficiency.",
        "Lift the pan and heating stops instantly, proving why",
    ],
    "noise-canceling-headphones-destructive-wave": [
        "Noise-canceling headphones don't block jet roar — they blast extra sound straight into your ears.",
        "How noise canceling headphones erase sound with sound relies on instant phase inversion.",
        "Outer microphones sample engine noise and fire an exact upside-down sound wave in microseconds.",
        "When positive peak meets negative valley at your eardrum, thirty decibels cancel into pure silence.",
        "Two loud waves add up to zero — which is why",
    ],
    "thermos-vacuum-flask-triple-barrier": [
        "One steel bottle keeps coffee piping hot for twelve hours or ice frozen for twenty four.",
        "How a thermos knows if your drink is hot or cold is trapped outer space.",
        "A near-empty vacuum gap between twin steel walls kills heat conduction and convection dead.",
        "Then an internal silver mirror bounces ninety five percent of infrared radiation right back inside.",
        "Blocking all three paths of heat at once explains how",
    ],
    "tesla-valve-one-way-no-moving-parts": [
        "Nikola Tesla patented a one-way check valve in nineteen twenty with zero moving parts.",
        "How Nikola Tesla's one-way valve works with zero moving parts is pure fluid geometry.",
        "Forward water glides straight through — while reverse flow bends around teardrop loops into itself.",
        "Those self-colliding vortices multiply reverse drag forty times over without a single spring.",
        "Even modern rocket engines still use it today because",
    ],
    "ice-skates-glide-nanolayer-physics": [
        "School textbooks got it wrong — skate blade pressure is not what melts ice under your feet.",
        "Why ice is slippery hides inside a microscopic two-nanometer liquid nanolayer.",
        "Blade pressure barely shifts freezing by zero point zero one degrees, while loose top molecules roll freely.",
        "That permanent molecular film keeps ice slick even down at minus thirty degrees Celsius.",
        "You surf a liquid skin two nanometers thick, proving that",
    ],
    "quicksand-human-body-floats-myth": [
        "Movies lied — it is physically impossible for a human body to sink all the way under quicksand.",
        "Why it is impossible to sink under quicksand comes down to simple Archimedes density.",
        "Quicksand weighs two grams per cubic centimeter — twice your body's density, locking you safely at the waist.",
        "Yanking one leg straight up fights vacuum suction equal to lifting an entire car.",
        "Lean back and wiggle your legs to float free — because",
    ],
    "mariana-trench-steel-ball-36-min": [
        "Drop a solid ten-kilogram steel ball into the deepest ocean, and it doesn't hit bottom fast.",
        "Drop a steel ball into Mariana Trench depth and the fall time breaks human intuition.",
        "Thick seawater drag locks the cannonball near five meters a second past Titanic and Everest depths.",
        "It plunges through freezing pitch darkness for thirty six straight minutes under one thousand atmospheres.",
        "Thirty six minutes of nonstop falling — imagine watching the moment you",
    ],
    "power-line-bird-100kv-zero-shock": [
        "Birds perch calmly on one-hundred-thousand-volt power lines every day without feeling a single spark.",
        "How birds sit on high voltage power lines safely comes down to zero voltage gap.",
        "Both tiny feet rest at the exact same one hundred thousand volts, so electrons rush straight past.",
        "Touch a second wire or grounded steel pole at once, and lethal current arcs instantly.",
        "Electricity ignores anything without a voltage gap, which is why",
    ],
    "fold-paper-42-times-reaches-moon": [
        "Fold one ordinary sheet of paper forty two times, and the stack reaches past the Moon.",
        "How you fold a piece of paper forty two times to reach the Moon is exponential math.",
        "At zero point one millimeters thick, twenty three folds hit one kilometer and thirty hit outer space.",
        "Fold forty two explodes to four hundred thirty nine thousand kilometers — clearing the Moon completely.",
        "Every single fold doubles the entire universe below it, so if you",
    ],
    "coin-black-hole-pocket-earth-mass": [
        "If a penny in your pocket suddenly became a black hole, it would weigh as much as Earth.",
        "A coin sized black hole in your pocket packs full Earth gravity into eighteen millimeters.",
        "Six sextillion tons of mass warp space so steeply that atoms shred in ten milliseconds.",
        "Within fifteen minutes, the entire planet beneath your shoes spirals inside that tiny dark sphere.",
        "Eighteen millimeters wide yet heavier than every ocean combined — imagine if",
    ],
    "water-jet-cutter-mach-3-titanium": [
        "Fire plain tap water through a tiny ruby jewel at Mach three, and it slices solid titanium.",
        "How a Mach three water jet cutter slices solid steel starts with six thousand atmospheres.",
        "That pressure — six times deeper than Mariana Trench — blasts water and garnet sand at one kilometer a second.",
        "The hair-thin supersonic beam carves through twenty centimeters of cold titanium with zero heat warp.",
        "Soft water becomes harder than industrial steel the instant you",
    ],
    "bullet-underwater-stops-3-meters": [
        "Fire a supersonic rifle bullet straight into a swimming pool, and it stops dead in one meter.",
        "Why a rifle bullet stops dead in one meter of water comes down to sheer liquid density.",
        "Because water packs one thousand times more mass than air, the nose slams an instant cavitation wall.",
        "Within two milliseconds, violent hydrodynamic drag shreds the lead core before it travels four feet.",
        "The faster the bullet enters the pool, the faster it shatters — which is why",
    ],
    "glass-shatters-resonance-frequency": [
        "Hit one exact musical pitch near a crystal glass, and sound alone shatters solid glass mid-air.",
        "How pure sound shatters solid crystal glass relies on matching its natural five-hundred-fifty-six hertz resonance.",
        "Every wave crest pushes the thin rim in perfect sync until the walls flex two whole millimeters.",
        "At one hundred five decibels, internal strain explodes past crystal limits in under two seconds.",
        "Invisible air waves tear solid crystal apart the exact moment you",
    ],
    "submarine-periscope-prism-optics": [
        "A submarine sits buried under ocean waves yet watches the sky clearly without leaking a single drop.",
        "How submarine periscopes bend light around corners never uses fragile bathroom mirrors.",
        "Instead, two solid forty-five-degree glass prisms bounce horizon light straight down an eighteen-meter tube.",
        "Sealed with bone-dry nitrogen gas, the prisms keep ninety-nine point nine percent brightness without fogging.",
        "Pure bent glass lets crews spy above the surface while hidden underwater because",
    ],
    "parachute-vs-skydiver-terminal-speed": [
        "One thin sheet of nylon slows a falling skydiver from two hundred kilometers an hour to walking speed.",
        "How a parachute slows two hundred kmh fall to eighteen kmh is ten times surface drag.",
        "At freefall, gravity and air resistance balance — until thirty square meters of fabric snap open overhead.",
        "Four G of upward braking slams speed down ninety percent in three seconds flat.",
        "You never actually shoot upward on camera — the cameraman just keeps falling past while you",
    ],
    # ===================== VELUM V13: 17-SECOND RAW CINEMA 115% LOOP CHAIN-BREAKERS =====================
    "swim-nuclear-reactor-pool-2-meters": [
        "Jump into a glowing nuclear reactor pool, and you actually survive.",
        "Reactor pool water cuts deadly radiation in half every seven centimeters.",
        "Near the top ladder, divers absorb less radiation than normal street air.",
        "Swim within two meters of the blue fuel core, and doses turn fatal.",
        "Plain water is the only shield keeping you alive when you",
    ],
    "mansa-musa-gold-crashed-economy": [
        "One man gave away so much free gold he crashed Earth's economy.",
        "Richest ruler Mansa Musa crossed Cairo carrying eighteen tons of pure gold.",
        "He handed gold bars to every merchant and beggar along the desert road.",
        "Gold flooded Egypt so hard its value collapsed for twelve straight years.",
        "Modern billionaires still look broke once you see why",
    ],
    "venus-without-spacesuit-one-second": [
        "Step onto Venus without a spacesuit, and three disasters strike at once.",
        "Venus surface pressure crushes your ribs like nine hundred meters underwater.",
        "At four hundred sixty-five degrees Celsius, solid lead melts around your boots.",
        "Toxic sulfuric acid clouds overhead vaporize before touching the scorching rock.",
        "Even Soviet titanium landers lasted just two hours, proving why",
    ],
    "single-fluffy-cloud-weighs-500-tons": [
        "That single white cloud floating overhead weighs five hundred metric tons.",
        "Why a single cumulus cloud weighs hundred elephants starts with hidden volume.",
        "Each cubic meter holds half a gram of water across one cubic kilometer.",
        "Billions of microscopic droplets ride rising warm air faster than gravity pulls.",
        "Your eyes never suspect that five-hundred-ton shadow until you ask how",
    ],
    "swallow-coin-battery-two-hour-burn": [
        "Doctors fear one swallowed lithium coin battery more than a razor blade.",
        "Wet throat tissue closes a live electric current across both battery poles.",
        "Zero acid leaks out — instead, electricity splits saliva into caustic lye.",
        "Within two hours, alkaline current burns through tissue like industrial drain cleaner.",
        "Even a dead remote battery holds enough voltage to explain why",
    ],
    "quietest-room-45-minutes-hear-blood": [
        "Lock yourself inside Earth's quietest room, and nobody lasts forty-five minutes.",
        "Quiet room wedges trap ninety-nine point nine percent of sound below negative twenty decibels.",
        "Within minutes, starving ears adapt and amplify your own body.",
        "You hear blood rushing past eardrums and joints scraping inside bone.",
        "Without wall echoes, your balance collapses in the dark the moment you",
    ],
    "jump-tunnel-through-earth-42-minutes": [
        "Jump into a tunnel drilled through Earth, and you never climb out.",
        "Earth gravity accelerates your drop past twenty-eight thousand kilometers per hour.",
        "At the glowing center, gravity hits zero while your speed peaks.",
        "Momentum shoots you upward until gravity stops you at the opposite rim.",
        "Forty-two minutes later, miss that edge and fall forever when you",
    ],
    "one-trillion-dollars-cash-skyscraper": [
        "Stack one trillion dollars in hundred-dollar bills, and billionaires look tiny.",
        "One trillion stacked hundred-dollar bills reach one thousand ninety kilometers into space.",
        "That paper tower punches nearly three times higher than the Space Station.",
        "Packed onto pallets, the cash fills giant freight warehouses wall to wall.",
        "Spending one million daily still takes twenty-seven centuries before you",
    ],
    "locked-inside-bank-vault-oxygen-clock": [
        "Trapped inside an airtight bank vault, low oxygen does not kill first.",
        "Inside a locked bank vault, every breath traps toxic carbon dioxide.",
        "Before oxygen runs low, rising CO2 hits eight percent and poisons blood.",
        "Modern steel vaults hide air vents and inner release latches inside.",
        "Panic burns air three times faster the very minute you",
    ],
    "pinhole-leak-deep-ocean-steel-laser": [
        "At deep submarine depth, a tiny pinhole water leak cuts like a blade.",
        "Six hundred meters down, deep ocean pressure crushes hulls at sixty atmospheres.",
        "A one-millimeter crack blasts seawater inward past three hundred kilometers an hour.",
        "Submarine crews hunt leaks waving a wooden broomstick, never bare hands.",
        "The wood snaps clean in half, showing what happens before you",
    ],
    "human-jaw-bite-shatter-own-teeth": [
        "Your jaw muscles pull hard enough to shatter your own teeth.",
        "Human jaw muscle bite force exceeds ninety kilograms on your back molars.",
        "Microscopic pressure sensors under tooth roots block full muscle contraction.",
        "During severe night grinding or shock, that protective brain brake slips.",
        "Solid tooth enamel cracks like glass the split second your brain forgets how",
    ],
    "if-sun-vanished-8-minutes-darkness": [
        "If the Sun vanished now, you would see daylight for eight minutes.",
        "Sunlight and gravity cross space at three hundred thousand kilometers per second.",
        "For five hundred seconds, Earth orbits emptiness under fake blue sky.",
        "Then noon snaps black and Earth slingshots straight into deep space.",
        "Oceans freeze over while deep vents survive long after you",
    ],
    # ===================== VELUM V14: 30-SECOND 3-ACT VISUAL TRUTH BLOCKBUSTER STORIES =====================
    "titanic-champagne-bottles-never-imploded": [
        "Nearly four kilometers underwater, ocean pressure crushed a carbon-fiber submarine in twenty milliseconds.",
        "Yet sitting beside the Titanic wreck are dozens of fragile 1912 glass champagne bottles that never broke.",
        "Down there, three hundred eighty atmospheres squeezes every square centimeter with the weight of two pickup trucks.",
        "So how did thin glass survive what destroyed an armored hull? It comes down to one sneaky trick inside the cork.",
        "As the Titanic sank, crushing water pushed each cork slowly inward until internal pressure matched the ocean outside.",
        "Hollow submarines fight the abyss and lose, while sealed champagne bottles surrendered—which explains why",
    ],
    "apollo-11-felt-tip-pen-saved-astronauts": [
        "Minutes before leaving the Moon, Buzz Aldrin accidentally snapped the one tiny switch meant to ignite their engine home.",
        "Apollo 11's lunar lander had zero backup ignition buttons, and the broken circuit breaker jammed deep inside the panel.",
        "Mission Control in Houston scrambled for hours while oxygen ticked down on the dusty Sea of Tranquility.",
        "Using a metal screwdriver risked short-circuiting the entire spacecraft and stranding both astronauts on the Moon forever.",
        "So Buzz pulled a cheap plastic felt-tip pen from his spacesuit pocket, jammed it into the broken slot, and pushed.",
        "The ascent rocket roared to life, proving a billion-dollar Moon mission survived thanks to a two-dollar marker—just",
    ],
    "chernobyl-elephants-foot-300-seconds": [
        "Hidden in a dark basement beneath Chernobyl sits a two-ton mass of melted nuclear fuel called the Elephant's Foot.",
        "When investigators found it in 1986, standing beside it for just three hundred seconds delivered a fatal dose.",
        "It was so radioactive that remote-controlled robots died instantly and camera film turned white from gamma rays.",
        "To capture the first clear photo, engineers pushed a mirror on wheels around the corner and snapped the reflection.",
        "Even wilder, when drills shattered trying to chip a sample, a guard shot it with an armor-piercing rifle.",
        "Forty years later it is still warm to the touch and deadly for a hundred thousand years—still",
    ],
    "soviet-pilot-ejected-empty-mig23-flew-900km": [
        "In 1989, a Soviet fighter pilot ejected over Poland and watched in shock as his empty jet kept flying west.",
        "Seconds after takeoff, his MiG-23's engine coughed and lost thrust, forcing him to pull the ejection handle immediately.",
        "Yet the instant his seat blasted clear, the engine restarted on its own and autopilot locked onto Germany.",
        "Two American F-15 fighters scrambled to intercept the intruder—and froze when they pulled alongside an empty cockpit.",
        "NATO refused to shoot it down over crowded cities, escorting the ghost jet across four countries for nine hundred kilometers.",
        "Only after fuel finally ran dry over Belgium did the pilotless warplane descend—ending the strangest flight since",
    ],
    "point-nemo-spacecraft-graveyard-iss": [
        "If you floated at one exact spot in the South Pacific, the nearest humans alive would be in outer space.",
        "Called Point Nemo, this ocean wasteland sits nearly two thousand seven hundred kilometers from the closest speck of land.",
        "Whenever the International Space Station passes overhead, astronauts four hundred kilometers up are six times closer than any island.",
        "Because ships almost never cross this dead zone, space agencies turned the seafloor beneath you into a spacecraft graveyard.",
        "Over two hundred sixty dead satellites and Russia's Mir space station rest four kilometers down in pitch darkness.",
        "In a few years, even the Space Station itself will splash down right there—the loneliest place on Earth where",
    ],
    "100-trillion-zimbabwe-bill-bus-ticket": [
        "Hold this real one-hundred-trillion-dollar banknote in your hand—in 2008, it could not even buy three eggs.",
        "During Zimbabwe's historic hyperinflation, government printing presses ran nonstop until everyday prices doubled every twenty-four hours.",
        "Waiters stopped printing menus because a cup of coffee literally cost twice as much before you finished drinking it.",
        "Commuters paid for bus rides before boarding, since the ticket price jumped higher by the time they arrived.",
        "At peak collapse, inflation hit seventy-nine billion percent a month, turning trillion-dollar bills into street litter.",
        "Ironically, collectors now pay over one hundred US dollars online just to own one—proving why people still",
    ],
    "gimli-glider-boeing-767-ran-out-of-fuel": [
        "At forty-one thousand feet over Canada, both engines on a packed Boeing 767 went completely silent.",
        "Air Canada Flight 143 had zero mechanical failures—ground crew mixed up pounds and kilograms while loading jet fuel.",
        "The airliner took off with barely half the fuel needed, turning sixty-nine passengers into the world's heaviest glider.",
        "With dead gauges and zero thrust, the captain remembered an abandoned military runway miles away and banked sharply.",
        "Nobody told him the old airstrip had become a drag-racing track packed with families and kids on bicycles.",
        "The silent jet skidded onto its nose just meters from the crowd with zero fatalities—all starting",
    ],
    "kessler-syndrome-one-paint-fleck-orbit": [
        "One tiny fleck of paint smaller than a grain of salt once punched a crater straight into a Space Shuttle windshield.",
        "In low Earth orbit, harmless specks of space debris race around the planet at twenty-eight thousand kilometers per hour.",
        "At ten times rifle-bullet speed, a millimeter aluminum chip hits with the kinetic punch of a bowling ball.",
        "NASA scientist Donald Kessler warned of a runaway chain reaction where one satellite collision breeds thousands of flying shards.",
        "Each new fragment shreds another satellite until an unstoppable shell of speeding metal wraps around our entire planet.",
        "If Kessler Syndrome ever locks in, humanity could be trapped on Earth for generations—all starting from",
    ],
    "worlds-deepest-hole-kola-stopped-12km": [
        "In the frozen Russian Arctic sits a rusted steel lid welded tightly over the deepest hole humans ever drilled.",
        "For nineteen years, Soviet engineers bored straight down into Earth's crust trying to shatter every geological record.",
        "At twelve point two kilometers deep—farther down than the Mariana Trench—the drill hit a surprise nobody predicted.",
        "Temperatures spiked to one hundred eighty degrees Celsius, turning solid granite into soft plastic that swallowed steel drill bits.",
        "Even stranger, seven kilometers underground they discovered trapped liquid water squeezed straight out of ancient minerals.",
        "Unable to keep the melting shaft open, crews bolted the nine-inch hole shut forever—leaving a welded cap",
    ],
    "netherland-tulip-bulb-cost-mansion-1637": [
        "In 1637, one single flower bulb sold in Amsterdam for the price of a luxury canal mansion.",
        "Known as the Semper Augustus tulip, its wild red-and-white stripes drove Dutch merchants into total financial madness.",
        "Traders mortgaged farms, breweries, and entire fortunes just to own paper contracts for bulbs still buried underground.",
        "The funniest twist? Those priceless stripes were not royal genetics—they were caused by a contagious plant virus.",
        "Then one freezing February morning in Haarlem, a single buyer refused to pay, and panic vaporized prices ninety-nine percent.",
        "Humanity's first mega-bubble taught markets a lesson nobody remembers before the next crash—back when",
    ],
    "byford-dolphin-9-atm-diving-bell-physics": [
        "Deep-sea saturation divers live for weeks inside tiny steel chambers pressurized nine times heavier than surface air.",
        "Working beneath freezing North Sea oil rigs, they breathe high-pressure helium so their lungs never collapse underwater.",
        "When a shift ends, a heavy steel diving bell locks onto the living chamber so pressure stays perfectly matched.",
        "Returning to sea-level air too fast turns dissolved gas into lethal bubbles—so decompression normally takes four slow days.",
        "In 1983 on the Byford Dolphin rig, one steel clamp opened a split second early, dropping nine atmospheres instantly.",
        "That tragic physics lesson rewrote offshore safety with mechanical interlocks making early release impossible while",
    ],
    "demon-core-criticality-blue-flash-1946": [
        "In 1946, one slipping flathead screwdriver inside a secret Los Alamos lab triggered a blinding blue flash of radiation.",
        "Physicist Louis Slotin was demonstrating a plutonium sphere nicknamed the Demon Core in front of seven colleagues.",
        "If two heavy beryllium shells closed completely around the sphere, the metal would instantly ignite a nuclear chain reaction.",
        "Ignoring safety shims, Slotin held the upper dome apart using only the tip of an ordinary metal screwdriver.",
        "When the blade slipped, blue ionized air lit the room—and Slotin flipped the shell off bare-handed in half a second.",
        "His split-second reflex saved everyone else in the room, yet sealed his fate—ending hands-on tests after",
    ],
    "apollo-13-duct-tape-co2-scrubber": [
        "Two hundred thousand miles from Earth, an oxygen tank exploded and turned Apollo 13 into a freezing coffin.",
        "Carbon dioxide poisoned the crew's air because their lunar lifeboat only accepted round filters.",
        "Spare scrubbers existed inside the dead command module, yet every single filter was square-shaped.",
        "Trapped in space, NASA engineers scrambled to build an adapter using only items already onboard.",
        "Using cardboard, plastic bags, and duct tape, they sealed the square filter into the round socket.",
        "Within minutes toxic gas dropped, bringing all three men home alive after",
    ],
    "skylab-gold-foil-parasol-saved-station-1973": [
        "Just sixty-three seconds after launch, NASA's first space station ripped off its own heat shield.",
        "Without thermal protection, Skylab baked past fifty-two degrees Celsius and poisoned its own cabin air.",
        "Mission planners feared the billion-dollar laboratory was permanently lost before astronauts even docked.",
        "Instead, engineers stitched a giant gold-foil parasol and sent a repair crew into orbit.",
        "Pushing the folded umbrella through a tiny scientific airlock, astronauts popped it open over the hull.",
        "Cabin temperatures plunged immediately, saving Skylab for three historic missions that began",
    ],
    "hubble-space-telescope-contact-lens-1993": [
        "When NASA launched the Hubble Space Telescope in 1990, every single cosmic photo came back blurry.",
        "A grinding machine error left its giant mirror flatter by one-fiftieth of a human hair.",
        "Billions of dollars seemed wasted on an orbiting observatory trapped hundreds of kilometers above Earth.",
        "So NASA built corrective contact-lens mirrors and launched spacewalking astronauts to perform eye surgery.",
        "Over five grueling spacewalks, crews bolted tiny coin-sized optics straight inside Hubble's instrument bay.",
        "Weeks later, razor-sharp galaxies stunned the world—erasing the nightmare that began",
    ],
    "concorde-stretched-25-centimeters-midflight": [
        "Every time the Concorde crossed the Atlantic at Mach two, the entire jet grew longer in mid-air.",
        "Friction against thin air heated its aluminum nose to one hundred twenty-seven degrees Celsius.",
        "That intense thermal expansion stretched the fuselage up to twenty-five centimeters from nose to tail.",
        "Inside the cockpit, engineers watched a literal gap open right behind their instrument panel.",
        "On Concorde's final flight, the flight engineer wedged his uniform cap inside that gap.",
        "Once the jet cooled on landing, it shrank shut—locking his cap inside forever after",
    ],
    "hoover-dam-concrete-cooling-pipes-1935": [
        "If engineers had poured Hoover Dam as one solid wall, the concrete would still be cooling today.",
        "Curing wet concrete releases fierce chemical heat that takes one hundred twenty-five years to escape.",
        "Left alone, the core would swell and crack the giant dam apart from the inside.",
        "So 1930s builders embedded nine hundred fifty kilometers of thin steel pipes inside the wall.",
        "Pumping ice-cold water through interlocking blocks froze the curing heat in just two years.",
        "Those sealed cooling pipes remain buried in solid rock—holding back Lake Mead since",
    ],
    "mount-st-helens-lateral-blast-1980": [
        "Volcanoes are supposed to erupt straight upward—until Mount St. Helens exploded sideways in 1980.",
        "Months of trapped magma swelled the mountain's northern flank out by one hundred fifty meters.",
        "At 8:32 a.m., a magnitude five earthquake triggered the largest landslide ever recorded.",
        "Uncorking the mountain horizontally unleashed a supersonic stone-filled blast faster than five hundred kilometers hourly.",
        "In minutes, six hundred square kilometers of dense green pine forest vanished flat like matchsticks.",
        "A four-hundred-meter summit disappeared in seconds, rewriting geology textbooks forever because",
    ],
    "chelyabinsk-meteor-shockwave-2013": [
        "In 2013, Russian commuters watched a meteor burn brighter than the sun—then rushed to windows.",
        "Thirty kilometers up, that house-sized asteroid exploded with thirty times the force of Hiroshima.",
        "Because light outruns sound, total silence fooled people into staring straight at the sky.",
        "Over two minutes later, the invisible shockwave finally slammed into Chelyabinsk across ninety kilometers.",
        "Flying glass injured fifteen hundred people while a seven-ton chunk punched through frozen Lake Chebarkul.",
        "Nobody heard a single boom before impact—proving why blinding sky flashes mean danger after",
    ],
    "voyager-1-pale-blue-dot-1990": [
        "Six billion kilometers from home, NASA ordered Voyager 1 to turn around for one final picture.",
        "To save power in deep space, engineers were about to switch its cameras off forever.",
        "Astronomer Carl Sagan begged mission control for one Pale Blue Dot portrait toward Earth.",
        "On Valentine's Day 1990, Voyager snapped sixty frames before going permanently blind.",
        "Inside one scattered sunbeam sat Earth—barely zero-point-twelve pixels wide, smaller than a grain of dust.",
        "Every human alive shared that fragile speck captured just before cameras died",
    ],
    "trieste-bathyscaphe-mariana-cracked-window": [
        "Nine kilometers down in the Mariana Trench, an explosion rocked Jacques Piccard's tiny steel submarine.",
        "Inside the bathyscaphe Trieste, an outer Plexiglas window had just cracked under crushing ocean weight.",
        "Instead of aborting the 1960 dive, Piccard and Don Walsh stayed calm and kept sinking.",
        "At nearly eleven kilometers deep, pressure hit eleven hundred atmospheres—like balancing skyscrapers on your thumb.",
        "Expecting a lifeless desert, their floodlight revealed a living flatfish gliding calmly across the seafloor.",
        "Twenty minutes on the bottom proved life thrives even at extreme depths",
    ],
    "james-webb-sunshield-300-degree-gap": [
        "One million miles from Earth, the James Webb Telescope survives a three-hundred-degree temperature cliff.",
        "Its sunlit side bakes hot enough to boil water while its gold mirrors freeze near absolute zero.",
        "Separating fire from ice is a five-layer sunshield no thicker than a single human hair.",
        "Unfolding that tennis-court kite required three hundred forty-four single-point mechanisms to fire without one jam.",
        "Every foil gap vents trapped heat sideways into deep space before reaching the mirrors.",
        "That paper-thin shield now unlocks infant galaxies billions of light-years away, sitting",
    ],
}


def _trim_at_word_boundary(text: str, max_chars: int) -> str:
    """Trim display strings cleanly at word boundaries, never cutting mid-word or mid-number."""
    cleaned = re.sub(r"\s+", " ", str(text or "").strip())
    if not cleaned or len(cleaned) <= max_chars:
        return cleaned
    words = cleaned.split(" ")
    acc: List[str] = []
    for w in words:
        candidate = " ".join(acc + [w])
        if len(candidate) <= max_chars:
            acc.append(w)
        else:
            break
    if not acc:
        # Never slice a single long word or number token (e.g. "$10,000,000,000,000,000,000")
        return words[0]
    return " ".join(acc).rstrip(",;:-—/ ")


def _topic_specific_beats(topic: Dict[str, Any], fmt: str) -> List[Dict[str, Any]]:
    """Build hyper-dense, zero-fluff documentary beats tailored to the topic's real numbers."""
    tid = topic["topic_id"]
    base_tid = re.sub(r"-(?:v\d+|part2(?:-\d+)?)$", "", tid)
    facts = topic["key_facts"]
    queries = topic.get("visual_queries", ["dark technology infrastructure", "data visualization grid"])

    def q(idx: int) -> str:
        return queries[idx % len(queries)]

    if base_tid.startswith("one-million-vs-one-billion"):
        shorts_beats = [
            {
                "narration": "One million seconds is just eleven and a half days.",
                "visual_type": "photo_grade",
                "plate_mode": "comparison_bars",
                "plate_data": {
                    "title": "THE TIME SCALE SHOCK",
                    "left_label": "1 MILLION SEC",
                    "left_value": 11.5,
                    "left_display": "11.5 DAYS",
                    "right_label": "1 BILLION SEC",
                    "right_value": 11574,
                    "right_display": "31.7 YEARS",
                    "ratio_badge": "1,000x GAP",
                },
                "visual_query": q(3),
                "hud_tag": "HOOK // SCALE 01",
                "hud_metric": "11.5 DAYS",
                "hud_delta": "10^6 SEC",
                "sfx": "sub_boom",
                "camera_motion": "zoom_in",
            },
            {
                "narration": "One billion seconds is thirty one point seven years.",
                "visual_type": "data_plate",
                "plate_mode": "metric_hero",
                "plate_data": {
                    "title": "ONE BILLION SECONDS",
                    "hero_value": "31.7 YRS",
                    "subtitle": "NEARLY HALF A HUMAN LIFETIME",
                    "accent": "amber",
                },
                "visual_query": q(3),
                "hud_tag": "RATIO // 1000X",
                "hud_metric": "31.7 YEARS",
                "hud_delta": "+99,900%",
                "sfx": "whoosh",
                "camera_motion": "zoom_out",
            },
            {
                "narration": "That single million vs billion scale comparison exposes a massive glitch in human perception.",
                "visual_type": "photo_grade",
                "visual_query": q(0),
                "hud_tag": "VSEO // PERCEPTION",
                "hud_metric": "0.1% GAP",
                "hud_delta": "COGNITIVE BIAS",
                "sfx": "tick",
                "camera_motion": "pan_right",
            },
            {
                "narration": "Your brain hears both words and treats them like close neighbors.",
                "visual_type": "photo_grade",
                "visual_query": q(2),
                "hud_tag": "NEURAL // SCALE",
                "hud_metric": "LOG ERROR",
                "hud_delta": "LINEAR BRAIN",
                "sfx": "none",
                "camera_motion": "zoom_in",
            },
            {
                "narration": "In reality, one million is literally zero point one percent of a billion.",
                "visual_type": "data_plate",
                "plate_mode": "comparison_bars",
                "plate_data": {
                    "title": "REAL PROPORTION",
                    "left_label": "$1,000,000",
                    "left_value": 1,
                    "left_display": "0.1%",
                    "right_label": "$1,000,000,000",
                    "right_value": 1000,
                    "right_display": "100%",
                    "ratio_badge": "1 : 1000",
                },
                "visual_query": q(1),
                "hud_tag": "RATIO // EXACT",
                "hud_metric": "0.10%",
                "hud_delta": "1 IN 1,000",
                "sfx": "sonar",
                "camera_motion": "zoom_in",
            },
            {
                "narration": "Now test this with real money.",
                "visual_type": "photo_grade",
                "visual_query": q(1),
                "hud_tag": "SIM // BURN RATE",
                "hud_metric": "$10,000/D",
                "hud_delta": "STRESS TEST",
                "sfx": "whoosh",
                "camera_motion": "pan_left",
            },
            {
                "narration": "Spend ten thousand dollars every single day starting tonight.",
                "visual_type": "data_plate",
                "plate_mode": "metric_hero",
                "plate_data": {
                    "title": "DAILY SPENDING RATE",
                    "hero_value": "$10,000",
                    "subtitle": "EVERY 24 HOURS WITHOUT STOPPING",
                    "accent": "cyan",
                },
                "visual_query": q(1),
                "hud_tag": "BURN // DAILY",
                "hud_metric": "$10,000",
                "hud_delta": "-10K / 24H",
                "sfx": "tick",
                "camera_motion": "zoom_in",
            },
            {
                "narration": "A millionaire goes completely broke in one hundred days.",
                "visual_type": "data_plate",
                "plate_mode": "timeline_scale",
                "plate_data": {
                    "title": "RUNWAY AT $10K / DAY",
                    "markers": [
                        {"label": "$1M", "value": "100 DAYS", "pct": 0.08, "color": "cyan"},
                        {"label": "$10M", "value": "2.7 YRS", "pct": 0.25, "color": "cyan"},
                        {"label": "$1B", "value": "273 YRS", "pct": 0.96, "color": "amber"},
                    ],
                },
                "visual_query": q(0),
                "hud_tag": "MILLIONAIRE",
                "hud_metric": "100 DAYS",
                "hud_delta": "EMPTY",
                "sfx": "glitch",
                "camera_motion": "pan_right",
            },
            {
                "narration": "A billionaire keeps spending for two hundred and seventy three years.",
                "visual_type": "photo_grade",
                "visual_query": q(0),
                "hud_tag": "BILLIONAIRE",
                "hud_metric": "273 YEARS",
                "hud_delta": "3.5 LIFETIMES",
                "sfx": "sub_boom",
                "camera_motion": "zoom_out",
            },
            {
                "narration": "Even weirder: stack one million dollars in hundred dollar bills.",
                "visual_type": "photo_grade",
                "visual_query": q(1),
                "hud_tag": "PHYSICAL // HEIGHT",
                "hud_metric": "1.09 M",
                "hud_delta": "WAIST HIGH",
                "sfx": "whoosh",
                "camera_motion": "drift_up",
            },
            {
                "narration": "The stack barely reaches waist height at one meter tall.",
                "visual_type": "data_plate",
                "plate_mode": "comparison_bars",
                "plate_data": {
                    "title": "CASH STACK HEIGHT ($100 BILLS)",
                    "left_label": "$1 MILLION",
                    "left_value": 1.09,
                    "left_display": "1.09 M",
                    "right_label": "$1 BILLION",
                    "right_value": 1092,
                    "right_display": "1,092 M",
                    "ratio_badge": "TALLER THAN BURJ KHALIFA",
                },
                "visual_query": q(0),
                "hud_tag": "STACK // $1M",
                "hud_metric": "1.09 M",
                "hud_delta": "10,000 BILLS",
                "sfx": "tick",
                "camera_motion": "zoom_in",
            },
            {
                "narration": "One billion dollars towers past one kilometer straight into the clouds.",
                "visual_type": "photo_grade",
                "visual_query": q(4),
                "hud_tag": "STACK // $1B",
                "hud_metric": "1,092 M",
                "hud_delta": "1.3x BURJ KHALIFA",
                "sfx": "riser",
                "camera_motion": "drift_up",
            },
            {
                "narration": "Now jump just one more word to one trillion seconds.",
                "visual_type": "data_plate",
                "plate_mode": "radar_alert",
                "plate_data": {
                    "title": "SCALE ANOMALY DETECTED",
                    "metric": "31,709 YEARS",
                    "subtitle": "ONE TRILLION SECONDS BACK TO THE ICE AGE",
                    "severity": "EXTREME",
                },
                "visual_query": q(4),
                "hud_tag": "ANOMALY // 10^12",
                "hud_metric": "31,709 YRS",
                "hud_delta": "ICE AGE ERA",
                "sfx": "sub_boom",
                "camera_motion": "zoom_in",
            },
            {
                "narration": "That stretches back thirty one thousand years to the Ice Age.",
                "visual_type": "photo_grade",
                "visual_query": q(4),
                "hud_tag": "TIMELINE // DEEP",
                "hud_metric": "-29,700 BC",
                "hud_delta": "HUMAN PREHISTORY",
                "sfx": "sonar",
                "camera_motion": "zoom_out",
            },
            {
                "narration": "Every extra zero does not add scale, it multiplies worlds apart.",
                "visual_type": "data_plate",
                "plate_mode": "system_nodes",
                "plate_data": {
                    "title": "EXPONENTIAL ARCHITECTURE",
                    "nodes": ["10^6 // 11.5D", "10^9 // 31.7Y", "10^12 // 31.7KY"],
                    "caption": "HUMAN INTUITION BREAKS ABOVE 10^6",
                },
                "visual_query": q(2),
                "hud_tag": "SYSTEM // RULE",
                "hud_metric": "10^3 STEP",
                "hud_delta": "NON-LINEAR",
                "sfx": "whoosh",
                "camera_motion": "pan_left",
            },
            {
                "narration": "Which is the exact blind spot that makes it so shocking when you remember—",
                "visual_type": "photo_grade",
                "visual_query": q(3),
                "hud_tag": "LOOP // REPLAY",
                "hud_metric": "RE-INDEXING",
                "hud_delta": "SEAMLESS",
                "sfx": "tick",
                "camera_motion": "zoom_in",
            },
        ]
        if fmt == "shorts":
            # Tight 9-beat (~98 words) viral pacing for Shorts; keep full 16 beats for Long-form
            shorts_beats = [shorts_beats[i] for i in (0, 1, 2, 6, 7, 8, 12, 13, 15)]
    elif base_tid in TOPIC_STORY_ARCS:
        # Build V5 viral retention beats: 6 ultra-tight beats (~22-27s, 72-94w) for Shorts, full arc for Long-form
        full_lines = TOPIC_STORY_ARCS[base_tid]
        if fmt == "shorts" and len(full_lines) > 6:
            mid = full_lines[2:-2]
            pick_indices = [
                0,
                max(1, (len(mid) - 1) // 2),
                len(mid) - 1,
            ]
            # Deduplicate while preserving narrative order
            chosen_mid: List[str] = []
            for pi in pick_indices:
                if 0 <= pi < len(mid) and mid[pi] not in chosen_mid:
                    chosen_mid.append(mid[pi])
            lines = full_lines[:2] + chosen_mid[:2] + [full_lines[-2], full_lines[-1]]
        else:
            lines = list(full_lines)

        f0, f1, f2, f3 = facts[0], facts[1], facts[2], facts[3]
        debate = topic.get("debate_hook") or {}
        debate_q = debate.get(
            "question",
            f"WOULD YOU HAVE GUESSED {f0['value']}?",
        )
        debate_a = debate.get("option_a", "MIND BLOWN")
        debate_b = debate.get("option_b", "ALREADY KNEW")

        def _units_comparable(fa: Dict[str, Any], fb: Dict[str, Any]) -> bool:
            ua = str(fa.get("unit", "")).strip().upper()
            ub = str(fb.get("unit", "")).strip().upper()
            if not ua or not ub:
                return False
            if ua == ub:
                return True
            dim_groups = (
                {"SEC", "MS", "DAYS", "YRS", "YEARS", "HRS", "MOS"},
                {"MM", "CM", "M", "KM", "UM"},
                {"USD", "K", "M", "B", "T"},
            )
            return any(ua in g and ub in g for g in dim_groups)

        # Only draw proportional 3D blocks / bar charts when units truly compare (ZERO apples-vs-oranges!)
        pair_01_comparable = _units_comparable(f0, f1)
        pair_23_comparable = _units_comparable(f2, f3)

        plate_sequence = [
            (
                "split_vs_clash",
                {
                    "title": _trim_at_word_boundary(topic.get("hook_subtext", "SCALE CLASH"), 34),
                    "left_label": _trim_at_word_boundary(f0["label"], 26),
                    "left_value": float(abs(f0["numeric"])) or 1.0,
                    "left_display": f0["value"],
                    "right_label": _trim_at_word_boundary(f1["label"], 26),
                    "right_value": float(abs(f1["numeric"])) or 100.0,
                    "right_display": f1["value"],
                    "ratio_badge": _trim_at_word_boundary(topic["shock_hook_stat"], 32),
                },
            ),
            (
                "visual_scale_blocks" if pair_01_comparable else "dual_fact_spotlight",
                {
                    "title": _trim_at_word_boundary(f"{f0['label']} vs {f1['label']}", 36),
                    "left_label": _trim_at_word_boundary(f0["label"], 24),
                    "left_value": float(abs(f0["numeric"])) or 1.0,
                    "left_display": f0["value"],
                    "right_label": _trim_at_word_boundary(f1["label"], 24),
                    "right_value": float(abs(f1["numeric"])) or 100.0,
                    "right_display": f1["value"],
                    "ratio_badge": _trim_at_word_boundary(topic["shock_hook_stat"], 32),
                },
            ),
            (
                "comparison_bars" if pair_23_comparable else "dual_fact_spotlight",
                {
                    "title": _trim_at_word_boundary(topic.get("hook_subtext", "KEY TELEMETRY"), 34),
                    "left_label": _trim_at_word_boundary(f2["label"], 24),
                    "left_value": float(abs(f2["numeric"])) or 10.0,
                    "left_display": f2["value"],
                    "right_label": _trim_at_word_boundary(f3["label"], 24),
                    "right_value": float(abs(f3["numeric"])) or 100.0,
                    "right_display": f3["value"],
                    "ratio_badge": _trim_at_word_boundary(topic.get("hook_subtext", "VERIFIED SCALE"), 32),
                },
            ),
            (
                "radar_alert",
                {
                    "title": _trim_at_word_boundary(f2["label"], 26),
                    "metric": f2["value"],
                    "subtitle": _trim_at_word_boundary(lines[min(5, len(lines) - 1)].upper(), 52),
                    "severity": "CRITICAL",
                },
            ),
        ]
        sfx_cycle = ["sub_boom", "whoosh", "tick", "sonar", "glitch", "riser"]
        motions = ["zoom_in", "pan_right", "zoom_out", "pan_left", "drift_up"]
        shorts_beats = []
        for idx, line in enumerate(lines):
            is_last = idx == len(lines) - 1
            fact_ref = facts[idx % len(facts)]
            if is_last:
                shorts_beats.append(
                    {
                        "narration": line,
                        "visual_type": "data_plate",
                        "plate_mode": "debate_cta_plate",
                        "plate_data": {
                            "question": debate_q,
                            "option_a": debate_a,
                            "option_b": debate_b,
                        },
                        "visual_query": q(idx),
                        "hud_tag": "DEBATE // LIVE",
                        "hud_metric": "YOUR CALL",
                        "hud_delta": "COMMENT",
                        "sfx": "sonar",
                        "camera_motion": "zoom_in",
                    }
                )
            else:
                # V5 Cinema-First Viral Pacing: Beat 0 ALWAYS opens on vivid full-bleed HD footage
                # (clean scroll-stopper thumbnail cover), then whip-zooms into animated data plates on Beats 1 & 3!
                use_plate = idx in (1, 3)
                plate_slot = 0 if idx == 1 else 1
                p_mode, p_data = plate_sequence[plate_slot % len(plate_sequence)]
                shorts_beats.append(
                    {
                        "narration": line,
                        "visual_type": "data_plate" if use_plate else "photo_grade",
                        "plate_mode": p_mode,
                        "plate_data": p_data if use_plate else {},
                        "visual_query": q(idx),
                        "hud_tag": f"VELUM · {idx + 1:02d}",
                        "hud_metric": fact_ref["value"],
                        "hud_delta": _trim_at_word_boundary(fact_ref["label"], 22),
                        "sfx": "sub_boom" if idx == 0 else ("riser" if idx == len(lines) - 2 else sfx_cycle[idx % len(sfx_cycle)]),
                        "camera_motion": motions[idx % len(motions)],
                    }
                )
    else:
        # Dynamic Wikipedia / Viewer-Requested documentary synthesizer (V5 native English + clean plates)
        f0, f1, f2, f3 = facts[0], facts[1], facts[2], facts[3]
        raw_wiki = re.sub(r"\([^)]{1,80}\)", "", topic.get("wiki_summary", ""))
        raw_wiki = re.sub(r"\s{2,}", " ", raw_wiki).strip()
        wiki_sentences = [
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+", raw_wiki)
            if 28 <= len(s.strip()) <= 165
        ]
        kw_title = str(topic.get("display_name") or topic["primary_keyword"])
        s0 = wiki_sentences[0] if len(wiki_sentences) > 0 else f"Real measurements around {kw_title} put the baseline right at {f0['value']}."
        s1 = wiki_sentences[1] if len(wiki_sentences) > 1 else f"When researchers zoom out, the verified scale reaches {f1['value']}."
        dyn_lines = [
            f"Almost nobody pictures the real scale behind {kw_title}.",
            s0,
            s1,
            f"Stack those numbers side by side: {f0['value']} against {f1['value']}.",
            "Did you already know this, or was it brand new? Tell us below and drop the next topic you want broken down.",
        ]
        debate = topic.get("debate_hook") or {}
        debate_q = str(debate.get("question") or "MIND BLOWN OR ALREADY KNEW?").upper()[:54]
        debate_a = str(debate.get("option_a") or "MIND BLOWN").upper()[:20]
        debate_b = str(debate.get("option_b") or "ALREADY KNEW").upper()[:20]
        shorts_beats = []
        for idx, line in enumerate(dyn_lines):
            is_last = idx == len(dyn_lines) - 1
            fact_ref = facts[idx % len(facts)]
            if is_last:
                p_mode = "debate_cta_plate"
                p_data = {
                    "question": debate_q,
                    "option_a": debate_a,
                    "option_b": debate_b,
                }
                vtype = "data_plate"
            else:
                use_plate = idx in (1, 3)
                vtype = "data_plate" if use_plate else "photo_grade"
                if idx == 1:
                    p_mode = "metric_hero"
                    p_data = {
                        "title": _trim_at_word_boundary(kw_title.upper(), 28),
                        "hero_value": _trim_at_word_boundary(topic["shock_hook_stat"], 24),
                        "subtitle": _trim_at_word_boundary(topic.get("hook_subtext", "VERIFIED SCALE"), 40),
                        "accent": "amber",
                    }
                else:
                    p_mode = "dual_fact_spotlight"
                    p_data = {
                        "title": _trim_at_word_boundary(f"{kw_title.upper()} // SCALE", 30),
                        "left_label": _trim_at_word_boundary(f0["label"], 22),
                        "left_display": f0["value"],
                        "right_label": _trim_at_word_boundary(f1["label"], 22),
                        "right_display": f1["value"],
                        "ratio_badge": "VERIFIED TELEMETRY",
                        "accent": "cyan",
                    }
            shorts_beats.append(
                {
                    "narration": line,
                    "visual_type": vtype,
                    "plate_mode": p_mode,
                    "plate_data": p_data if vtype == "data_plate" else {},
                    "visual_query": q(idx),
                    "hud_tag": f"VELUM · {idx + 1:02d}",
                    "hud_metric": fact_ref["value"],
                    "hud_delta": _trim_at_word_boundary(fact_ref["label"], 22),
                    "sfx": "sub_boom" if idx == 0 else ("sonar" if is_last else ("whoosh" if idx == 3 else "tick")),
                    "camera_motion": ["zoom_in", "pan_right", "zoom_out", "pan_left"][idx % 4],
                }
            )

    if fmt == "longform":
        # VELUM V10.1 WATCH-HOUR ENGINE: True 8.0-9.5 minute (1,150-1,380w) 10-Chapter Full-Screen HD Mega Documentary!
        # Chains the lead topic + 9 high-curiosity verified stories -> mid-roll ad eligible, real clickable YouTube Chapters,
        # 100% real moving HD cinema (photo_grade), floating Apple/Vox glass pills, zero PowerPoint slide boxes!
        f0, f1, f2, f3 = facts[0], facts[1], facts[2], facts[3]
        kw = topic["primary_keyword"]
        lead_title = _trim_at_word_boundary(str(topic.get("shock_hook_stat", kw)).upper(), 28)

        def _clean_doc_line(line: str, fallback_subject: str) -> str:
            txt = str(line or "").strip()
            # Strip per-Short "Subscribe..." micro-CTAs so a 10-chapter doc doesn't repeat Subscribe 10 times
            if re.match(r"^subscribe\b", txt, flags=re.IGNORECASE):
                return (
                    f"And that single hidden rule behind {fallback_subject.lower()} proves how tiny details "
                    f"quietly control huge outcomes in everyday life."
                )
            if txt.rstrip().endswith(("to", "you", "why", "never", "can", "how", "before", "loops", "day", "than", "yet", "explain")):
                return (
                    f"Once you see the real numbers behind {fallback_subject.lower()}, "
                    f"the entire system suddenly makes total sense."
                )
            return txt

        lead_beats: List[Dict[str, Any]] = []
        for idx_l, b in enumerate(shorts_beats):
            nb = dict(b)
            nb["narration"] = _clean_doc_line(nb["narration"], lead_title)
            nb["visual_type"] = "photo_grade"
            nb["visual_query"] = q(idx_l)
            nb["chapter_index"] = 1
            nb["chapter_title"] = f"1. {lead_title.title()}"
            nb["v10_chapter_badge"] = f"CH 01 / 10 · {lead_title[:24]}"
            nb["v10_accent"] = "cyan"
            if idx_l in (1, 3):
                cf = facts[0] if idx_l == 1 else facts[min(1, len(facts) - 1)]
                nb["v10_show_stat"] = True
                nb["v10_stat_metric"] = str(cf["value"])
                nb["v10_stat_label"] = str(cf["label"])
            else:
                nb["v10_show_stat"] = False
                nb["v10_stat_metric"] = ""
                nb["v10_stat_label"] = ""
            lead_beats.append(nb)

        expanded: List[Dict[str, Any]] = [
            {
                "narration": (
                    f"Starting right now with {kw}: hidden inside ordinary flights, oceans, highways, and the laws of physics "
                    f"are ten shocking realities most people walk past every day without noticing. "
                    f"Over the next eight minutes, we are decoding all ten verified mysteries from first principles."
                ),
                "visual_type": "photo_grade",
                "visual_query": q(0),
                "chapter_index": 1,
                "chapter_title": f"1. {lead_title.title()}",
                "v10_chapter_badge": f"CH 01 / 10 · {lead_title[:24]}",
                "v10_show_stat": False,
                "v10_stat_metric": "",
                "v10_stat_label": "",
                "v10_accent": "amber",
                "hud_tag": "CH 01 / 10 · INTRO",
                "hud_metric": lead_title[:18],
                "hud_delta": "10 HIDDEN REALITIES",
                "sfx": "sub_boom",
                "camera_motion": "zoom_in",
            }
        ]
        expanded.extend(lead_beats)

        # Rich 15-story companion pool (combining our 10 Primal Viral V10 stories + top physical mysteries)
        # Each tuple: (topic_id, short_title, stat_metric, stat_label, queries_list, accent, bridge_narration)
        mega_pool = [
            (
                "pilots-never-eat-same-meal",
                "PILOT MEAL BAN",
                "10 CREW POISONED",
                "1982 INCIDENT",
                [
                    "airplane cockpit pilots flying clouds",
                    "commercial airplane taking off runway sunset",
                    "airline meal tray food cabin",
                    "passenger jet flying high altitude sky",
                    "pilot hand aircraft controls cockpit instruments",
                    "commercial airplane landing runway night lights",
                ],
                "cyan",
                "Next, step inside the cockpit of a commercial airliner at thirty six thousand feet, where one strict survival rule forbids two pilots from sharing lunch.",
            ),
            (
                "antimatter-62-trillion-one-gram",
                "$62T ANTIMATTER",
                "$62.5 TRILLION",
                "PER SINGLE GRAM",
                [
                    "particle accelerator physics laboratory glowing",
                    "gold bullion bars gleaming dark vault",
                    "nuclear energy plasma light physics",
                    "outer space galaxy nebula stars",
                    "futuristic science laboratory laser beam",
                    "rocket launch fire night sky",
                ],
                "amber",
                "Moving from hidden aviation rules to extreme value, imagine a material so difficult to manufacture that one single gram costs more than half the global economy.",
            ),
            (
                "space-without-helmet-15-seconds",
                "15 SEC IN SPACE",
                "15 SECONDS",
                "CONSCIOUSNESS LIMIT",
                [
                    "astronaut floating outer space earth",
                    "earth horizon view from space orbit",
                    "boiling water bubbles macro slow motion",
                    "space station solar panels dark void",
                    "human eye closeup reflection dark",
                    "stars deep space universe galaxy",
                ],
                "coral",
                "Hollywood movies love showing astronauts exploding in outer space, yet real NASA vacuum physics reveals something far eerier happens in just fifteen seconds.",
            ),
            (
                "airplane-seats-misaligned-windows",
                "MISALIGNED WINDOWS",
                "35 IN -> 28 IN",
                "SEAT PITCH DROP",
                [
                    "airplane passenger window clouds view",
                    "airplane cabin seats aisle interior",
                    "aircraft factory fuselage manufacturing metal",
                    "airport terminal passengers boarding plane",
                    "commercial jet wing flying above clouds",
                    "busy international airport runway planes",
                ],
                "cyan",
                "Have you ever paid extra for a window seat only to spend five hours staring at a blank plastic wall? The hidden reason is bolted straight into the cabin floor.",
            ),
            (
                "all-humans-sugar-cube-density",
                "HUMANITY IN 1 CUBE",
                "99.9999999%",
                "EMPTY ATOM SPACE",
                [
                    "crowded city crosswalk people aerial",
                    "white sugar cubes macro close up",
                    "giant football stadium aerial view",
                    "microscopic atomic glowing particles light",
                    "earth planet population city lights night",
                    "neutron star space cosmos glowing",
                ],
                "coral",
                "We are halfway through our ten realities — if you are enjoying deep verified breakdowns like this, hit subscribe right now so you never miss our next documentary. Now picture every single human alive compressed into one sugar cube.",
            ),
            (
                "deepest-hole-mariana-everest-scale",
                "EVEREST IN MARIANA",
                "+2,135 METERS",
                "WATER ABOVE SUMMIT",
                [
                    "mount everest snow mountain peak clouds",
                    "deep blue ocean waves aerial dark",
                    "underwater sunlight rays fading dark abyss",
                    "deep sea submarine ocean exploration",
                    "bioluminescent deep sea jellyfish dark",
                    "pacific ocean storm waves massive",
                ],
                "cyan",
                "Now leave the atomic scale behind and plunge straight into the darkest trench on planet Earth, where the tallest mountain on land vanishes without a trace.",
            ),
            (
                "highway-cat-eyes-secret-colors",
                "HIGHWAY COLOR CODE",
                "RED = WRONG WAY",
                "LIFE-SAVING SIGNAL",
                [
                    "highway road night car headlights driving",
                    "car driving night rain asphalt road",
                    "fire truck emergency lights night street",
                    "traffic red taillights highway night",
                    "empty highway sunset road lines",
                    "sports car driving night tunnel lights",
                ],
                "coral",
                "Back on dry land, every highway you drive at night hides a silent, zero-electricity color code embedded in the asphalt that can literally save your life.",
            ),
            (
                "amazon-money-per-second-scale",
                "AMAZON $20K/SEC",
                "$20,000 / SEC",
                "LIVE REVENUE SPEED",
                [
                    "giant logistics warehouse conveyor boxes",
                    "delivery van cargo packages city",
                    "modern server room data center lights",
                    "cargo airplane freight airport night",
                    "dollar bills cash money counting",
                    "global shipping port containers aerial",
                ],
                "amber",
                "While you watch the next sixty seconds of this documentary, one global logistics giant will pull in more than a million dollars — mostly from a business you cannot even hold in your hand.",
            ),
            (
                "lightning-5x-hotter-than-sun",
                "LIGHTNING 5X SUN",
                "30,000 °C",
                "5X SOLAR SURFACE",
                [
                    "lightning bolt thunderstorm dark night sky",
                    "solar flare sun surface fire space",
                    "dramatic storm clouds rain lightning",
                    "electric plasma arc high voltage sparks",
                    "city skyline thunderstorm lightning strike",
                    "earth storm clouds from space",
                ],
                "amber",
                "Look up during any summer storm and you are watching a razor-thin bolt of plasma flash five times hotter than the surface of our own Sun.",
            ),
            (
                "deadliest-depth-free-dive-limit",
                "FREEDIVE REFLEX",
                "214 METERS",
                "ONE SINGLE BREATH",
                [
                    "freediver swimming deep blue ocean underwater",
                    "underwater swimmer diving sunlight rays",
                    "deep dark blue ocean abyss water",
                    "human heart rate monitor pulse",
                    "whale swimming deep blue ocean",
                    "swimmer surfacing ocean water sunlight",
                ],
                "cyan",
                "Even more unbelievable than ocean trenches is what happens inside your own ribcage when a human dives two hundred meters down on a single breath.",
            ),
            (
                "elevator-freefall-wedge-brake",
                "ELEVATOR WEDGE BRAKE",
                "0.12 SEC LOCK",
                "MECHANICAL CLAMP",
                [
                    "modern glass skyscraper elevator interior",
                    "steel wire rope cables industrial macro",
                    "skyscraper city skyline aerial view",
                    "mechanical gears steel engineering close up",
                    "high rise building lobby architecture",
                    "industrial hydraulic machinery metal",
                ],
                "cyan",
                "Next time you step into a skyscraper elevator and worry about snapping cables, remember the century-old mechanical trap waiting silently underneath your shoes.",
            ),
            (
                "sr71-blackbird-fuel-leak-mach3",
                "SR-71 MACH 3.2",
                "315 °C HEAT",
                "TITANIUM EXPANSION",
                [
                    "supersonic fighter jet aircraft runway",
                    "jet engine afterburner flame night",
                    "titanium metal aerospace engineering",
                    "high altitude blue sky stratosphere earth",
                    "military aircraft hangar silhouette",
                    "supersonic jet flying clouds sunset",
                ],
                "amber",
                "Finally, look at the fastest jet ever built — a titanium spy plane engineered so radically that it had to drip fuel straight onto the tarmac before takeoff.",
            ),
        ]

        eligible = [c for c in mega_pool if c[0] != base_tid]
        rot_offset = int(hashlib.md5(base_tid.encode("utf-8")).hexdigest()[:8], 16) % max(len(eligible), 1)
        rotated = eligible[rot_offset:] + eligible[:rot_offset]
        chosen_companions = rotated[:9]

        motions = ["zoom_in", "pan_right", "zoom_out", "pan_left", "drift_up"]
        for ch_idx, (c_tid, c_title, c_metric, c_stat_lbl, c_queries, c_accent, c_bridge) in enumerate(chosen_companions, start=2):
            arc_lines = list(TOPIC_STORY_ARCS.get(c_tid, []))
            if not arc_lines:
                continue
            ch_title_clean = f"{ch_idx}. {c_title.title()}"
            ch_badge = f"CH {ch_idx:02d} / 10 · {c_title[:24]}"
            expanded.append(
                {
                    "narration": c_bridge,
                    "visual_type": "photo_grade",
                    "visual_query": c_queries[0],
                    "chapter_index": ch_idx,
                    "chapter_title": ch_title_clean,
                    "v10_chapter_badge": ch_badge,
                    "v10_show_stat": True,
                    "v10_stat_metric": c_metric,
                    "v10_stat_label": c_stat_lbl,
                    "v10_accent": c_accent,
                    "hud_tag": ch_badge,
                    "hud_metric": c_metric,
                    "hud_delta": f"CHAPTER {ch_idx}/10",
                    "sfx": "whoosh",
                    "camera_motion": motions[ch_idx % len(motions)],
                }
            )
            for l_idx, raw_line in enumerate(arc_lines):
                cleaned_line = _clean_doc_line(raw_line, c_title)
                expanded.append(
                    {
                        "narration": cleaned_line,
                        "visual_type": "photo_grade",
                        "visual_query": c_queries[(l_idx + 1) % len(c_queries)],
                        "chapter_index": ch_idx,
                        "chapter_title": ch_title_clean,
                        "v10_chapter_badge": ch_badge,
                        "v10_show_stat": l_idx == 2,
                        "v10_stat_metric": c_metric if l_idx == 2 else "",
                        "v10_stat_label": c_stat_lbl if l_idx == 2 else "",
                        "v10_accent": c_accent,
                        "hud_tag": f"CH {ch_idx:02d} · {l_idx + 1:02d}",
                        "hud_metric": c_metric,
                        "hud_delta": c_title[:18],
                        "sfx": "sub_boom" if l_idx == len(arc_lines) - 2 else ("whoosh" if l_idx % 2 == 0 else "tick"),
                        "camera_motion": motions[(ch_idx + l_idx) % len(motions)],
                    }
                )

        # High-converting documentary finale driving subscriptions + comment velocity
        expanded.append(
            {
                "narration": (
                    "Ten completely different corners of reality — from cockpit survival rules and sixty two trillion dollar antimatter "
                    "to the crushing depths of the Mariana Trench — all governed by hidden numbers most people never see. "
                    "Which of these ten shocked you the most? Drop the number in the comments right now, and subscribe to Velum Dispatch "
                    "for daily full-screen reality breakdowns and weekly deep-dive documentaries."
                ),
                "visual_type": "photo_grade",
                "visual_query": "earth from space night city lights glowing",
                "chapter_index": 11,
                "chapter_title": "Outro: Which Reality Shocked You Most?",
                "v10_chapter_badge": "VELUM DISPATCH · SUBSCRIBE",
                "v10_show_stat": True,
                "v10_stat_metric": "10 / 10 DECODED",
                "v10_stat_label": "COMMENT YOUR PICK",
                "v10_accent": "amber",
                "hud_tag": "VELUM DISPATCH · NEXT",
                "hud_metric": "10 / 10 DECODED",
                "hud_delta": "SUBSCRIBE",
                "sfx": "sonar",
                "camera_motion": "zoom_out",
            }
        )
        return expanded

    return shorts_beats


class ScriptEngine:
    """Produces retention-locked, VSEO-verified scripts ready for audio & visual synthesis."""

    def __init__(self, llm: Optional[ZeroCostLLMClient] = None) -> None:
        self.llm = llm or ZeroCostLLMClient()

    def _sanitize_anti_slop(self, text: str) -> str:
        cleaned = text.strip()
        for phrase in BANNED_SLOP_PHRASES:
            cleaned = re.sub(re.escape(phrase), "", cleaned, flags=re.IGNORECASE)
        return re.sub(r"\s{2,}", " ", cleaned).strip()

    def _verify_vseo_first_15s(self, beats: List[Dict[str, Any]], primary_keyword: str) -> bool:
        """Ensure core topic keywords appear naturally inside the opening ~15 seconds without robotic stuffing."""
        opening_words: List[str] = []
        for b in beats:
            opening_words.extend(b["narration"].split())
            if len(opening_words) >= 48:
                break
        opening_text = " ".join(opening_words).lower()
        stop = {"how", "why", "the", "and", "for", "can", "you", "are", "with", "each", "long", "vs"}
        kw_tokens = [
            tok for tok in re.findall(r"[a-z0-9]+", primary_keyword.lower())
            if len(tok) > 2 and tok not in stop
        ]
        if not kw_tokens:
            return True
        matched = sum(1 for tok in kw_tokens if tok in opening_text or (len(tok) > 4 and tok[:-1] in opening_text))
        return matched >= max(1, (len(kw_tokens) + 1) // 2)

    def _apply_part2_continuity_hook(
        self, beats: List[Dict[str, Any]], topic: Dict[str, Any]
    ) -> None:
        """Preserve cold-scroll standalone Beat 0 hook on Part-2 sequels (V5 swipe-rate fix)."""
        if topic.get("is_part2_followup") and beats:
            logger.debug(
                "V5 standalone cold-scroll hook preserved for winning-pillar sequel %s",
                topic.get("topic_id", ""),
            )

    def _apply_viewer_request_hook(
        self, beats: List[Dict[str, Any]], topic: Dict[str, Any]
    ) -> None:
        """Credit viewers naturally at Beat 0 when producing a harvested viewer-requested topic."""
        if not topic.get("is_viewer_requested") or not beats:
            return
        first_narr = str(beats[0].get("narration", "")).strip()
        if not first_narr:
            return
        low = first_narr.lower()
        if low.startswith("a viewer asked") or low.startswith("one of you asked"):
            return
        beats[0]["narration"] = f"A viewer asked us to break this down. {first_narr}"

    @staticmethod
    def _count_words(beats: List[Dict[str, Any]]) -> int:
        return sum(len(str(b.get("narration", "")).split()) for b in beats)

    @staticmethod
    def _trim_verbose_clauses(text: str, max_trim: int) -> str:
        """Trim concise redundant modifiers without breaking sentence grammar."""
        updated = text
        redundant_swaps = (
            (r"\bevery single\b", "every"),
            (r"\bin human history\b", "ever"),
            (r"\bin your entire life\b", "in your life"),
            (r"\bright now while sitting still\b", "sitting still"),
            (r"\bcompletely untouched\b", "untouched"),
            (r"\bcompletely stopped\b", "stopped"),
            (r"\bcompletely broke\b", "broke"),
            (r"\bcompletely empty\b", "empty"),
            (r"\bcompletely underwater\b", "underwater"),
            (r"\bdirectly on top of\b", "on top of"),
            (r"\bstraight down into\b", "down into"),
            (r"\bthe exact same\b", "the same"),
            (r"\bactually\s+", ""),
            (r"\bliterally\s+", ""),
            (r"\bsimply\s+", ""),
            (r"\bjust\s+", ""),
            (r"\s+—\s+", ", "),
        )
        words_before = len(updated.split())
        for pattern, repl in redundant_swaps:
            if words_before - len(updated.split()) >= max_trim:
                break
            candidate = re.sub(pattern, repl, updated, count=1, flags=re.IGNORECASE)
            candidate = re.sub(r"\s{2,}", " ", candidate).strip()
            if candidate and candidate != updated:
                # Preserve capitalization of first character
                if updated[0].isupper() and candidate[0].islower():
                    candidate = candidate[0].upper() + candidate[1:]
                updated = candidate
        return updated

    def _enforce_shorts_word_budget(
        self,
        beats: List[Dict[str, Any]],
        topic: Dict[str, Any],
        min_words: int = SHORTS_MIN_WORDS,
        max_words: int = SHORTS_MAX_WORDS,
    ) -> List[Dict[str, Any]]:
        """Keep every Shorts script tightly within 85-108 words (~28-35s at +16%) cleanly."""
        trimmed = [dict(b) for b in beats]

        # 1. Remove lowest-priority interior beats (protecting Beat 0 Hook, Beat 1 VSEO,
        #    Beat -2 Climax/Twist, and Beat -1 Debate CTA / Loop) until <= max_words.
        while self._count_words(trimmed) > max_words and len(trimmed) > 5:
            cur_words = self._count_words(trimmed)
            removable_indices = list(range(2, len(trimmed) - 2))
            if not removable_indices:
                break
            best_idx = min(
                removable_indices,
                key=lambda i: (
                    0 if (cur_words - len(trimmed[i]["narration"].split())) >= min_words else 1,
                    abs((cur_words - len(trimmed[i]["narration"].split())) - SHORTS_TARGET_WORDS),
                ),
            )
            trimmed.pop(best_idx)

        # 2. If still slightly above max_words, tighten redundant filler phrases on beats >= 2
        if self._count_words(trimmed) > max_words:
            for idx in range(len(trimmed) - 1, 1, -1):
                excess = self._count_words(trimmed) - max_words
                if excess <= 0:
                    break
                trimmed[idx]["narration"] = self._trim_verbose_clauses(
                    trimmed[idx]["narration"], excess
                )

        # 3. If still above max_words with >4 beats, drop one more interior beat (keep >=4 beats)
        if self._count_words(trimmed) > max_words and len(trimmed) > 4:
            cur_words = self._count_words(trimmed)
            candidates = list(range(2, len(trimmed) - 1))
            if candidates:
                drop_idx = min(
                    candidates,
                    key=lambda i: abs((cur_words - len(trimmed[i]["narration"].split())) - SHORTS_TARGET_WORDS),
                )
                trimmed.pop(drop_idx)

        # 4. Final precision guard if an exceptionally verbose beat still pushes > max_words
        if self._count_words(trimmed) > max_words:
            for idx in range(len(trimmed) - 2, 1, -1):
                excess = self._count_words(trimmed) - max_words
                if excess <= 0:
                    break
                narr = trimmed[idx]["narration"]
                # Split on secondary clause if clean and still meaningful
                for sep in ("; ", ": ", ", "):
                    if sep in narr:
                        head = narr.split(sep, 1)[0].strip()
                        if len(head.split()) >= 7 and (len(narr.split()) - len(head.split())) >= 2:
                            if head[-1] not in ".!?":
                                head += "."
                            trimmed[idx]["narration"] = head
                            break

        # 5. Pad cleanly with verified numeric fact beat if trimming dropped below min_words
        facts = topic.get("key_facts", [])
        fact_cursor = 0
        while self._count_words(trimmed) < min_words and fact_cursor < max(len(facts), 2):
            if fact_cursor < len(facts):
                f = facts[fact_cursor]
                extra_line = (
                    f"Look at {str(f.get('label', 'the baseline')).lower()}: "
                    f"verified measurements put it right at {f.get('value', 'extreme scale')}."
                )
                hud_metric = str(f.get("value", topic["shock_hook_stat"])).upper()
                hud_delta = _trim_at_word_boundary(str(f.get("label", "VERIFIED")).upper(), 22)
            else:
                extra_line = "Once you put these real numbers side by side, your intuition completely resets."
                hud_metric = str(topic["shock_hook_stat"]).upper()
                hud_delta = "SCALE CHECK"

            insert_at = max(2, len(trimmed) - 1)
            ref_beat = trimmed[min(insert_at - 1, len(trimmed) - 1)]
            # Only insert if it won't overshoot max_words
            if self._count_words(trimmed) + len(extra_line.split()) <= max_words:
                trimmed.insert(
                    insert_at,
                    {
                        "index": insert_at + 1,
                        "target_duration": 2.1,
                        "narration": extra_line,
                        "visual_type": "photo_grade" if ref_beat.get("visual_type") == "data_plate" else "data_plate",
                        "plate_mode": "metric_hero",
                        "plate_data": {
                            "title": hud_delta,
                            "hero_value": hud_metric,
                            "subtitle": _trim_at_word_boundary(topic.get("hook_subtext", "VERIFIED TELEMETRY"), 42),
                            "accent": "amber",
                        },
                        "visual_query": ref_beat.get("visual_query", topic["primary_keyword"]),
                        "hud_tag": f"VELUM · {insert_at + 1:02d}",
                        "hud_metric": hud_metric,
                        "hud_delta": hud_delta,
                        "hud_progress": 0.75,
                        "sfx": "tick",
                        "camera_motion": "zoom_in",
                    },
                )
            else:
                # Short 6-word boost if a full beat would overshoot max_words
                short_boost = "Verified numbers change the whole picture."
                if self._count_words(trimmed) + len(short_boost.split()) <= max_words:
                    trimmed[insert_at - 1]["narration"] = (
                        f"{trimmed[insert_at - 1]['narration'].rstrip('.!?')}. {short_boost}"
                    )
                break
            fact_cursor += 1

        # Re-index and recompute monotonic HUD progress
        total = max(len(trimmed), 1)
        for i, b in enumerate(trimmed):
            b["index"] = i + 1
            words = max(1, len(b["narration"].split()))
            b["target_duration"] = max(1.6, min(2.5, round(words / 3.1, 2)))
            b["hud_progress"] = round((i + 1) / total, 3)

        return trimmed

    def _enrich_v6_schematic_beats(
        self, beats: List[Dict[str, Any]], topic: Dict[str, Any]
    ) -> None:
        """Attach VELUM V6 2D schematic renderer modes, 2-line editorial headlines & citations."""
        if not beats:
            return
        tid = str(topic.get("topic_id", "")).lower()
        pillar = str(topic.get("pillar", "science_anomalies")).lower()
        blob = f"{tid} {topic.get('primary_keyword', '')} {topic.get('hook_subtext', '')}".lower()
        facts = topic.get("key_facts") or [
            {"label": "PRIMARY METRIC", "value": str(topic.get("shock_hook_stat", "EXTREME")), "numeric": 100.0},
            {"label": "SECONDARY SCALE", "value": "1,000X", "numeric": 1000.0},
            {"label": "LIMIT", "value": "CRITICAL", "numeric": 99.0},
            {"label": "RATIO", "value": "VERIFIED", "numeric": 10.0},
        ]
        while len(facts) < 4:
            facts.append(facts[-1])
        f0, f1, f2, f3 = facts[0], facts[1], facts[2], facts[3]

        # Select authoritative domain source citation + bespoke V7 physical mechanism renderer
        v7_mech_map = {
            "elevator-freefall-wedge-brake": ("mech_elevator_brake", "ASME / OTIS ENGINEERING"),
            "sr71-blackbird-fuel-leak-mach3": ("mech_sr71_blackbird", "LOCKHEED / NASA"),
            "train-wheels-cone-steering-trick": ("mech_train_wheel_cone", "UIC / RAIL PHYSICS"),
            "airplane-window-tiny-hole-secret": ("mech_airplane_window", "FAA / BOEING"),
            "volcano-trash-drop-explosion": ("mech_volcano_eruption", "USGS / VOLCANOLOGY"),
            "bridge-metal-expansion-teeth": ("mech_bridge_teeth", "ASCE / STRUCTURAL"),
            "nuclear-submarine-25-years-underwater": ("mech_nuclear_sub", "US NAVY / DOE"),
            "deep-sea-diver-pure-oxygen-toxic": ("mech_diver_oxygen", "NOAA / DAN DIVING"),
            "cargo-ship-250k-tons-float-physics": ("mech_cargo_ship", "IMO / NAVAL ARCH"),
            "spacesuit-vacuum-balloon-layers": ("mech_spacesuit_layers", "NASA JSC"),
            "dam-arch-water-pressure-curve": ("mech_dam_arch", "USBR / STRUCTURAL"),
            "bulletproof-glass-polycarbonate-layers": ("mech_bulletproof_glass", "NIJ / BALLISTICS"),
            "helicopter-autorotation-engine-failure": ("mech_helicopter_autorotation", "FAA / ROTORCRAFT"),
            "golf-ball-dimples-turbulence-drag": ("mech_golf_dimples", "NASA / AERODYNAMICS"),
            "car-crumple-zone-impact-physics": ("mech_crumple_zone", "IIHS / CRASH PHYSICS"),
            "toilet-siphon-u-bend-trap": ("mech_siphon_trap", "FLUID MECHANICS"),
            "microwave-mesh-door-faraday-cage": ("mech_microwave_faraday", "IEEE / ELECTROMAGNETICS"),
            "induction-stove-cold-glass-hot-pan": ("mech_induction_eddy", "IEEE / INDUCTION PHYSICS"),
            "noise-canceling-headphones-destructive-wave": ("mech_noise_cancel_wave", "ACOUSTIC PHYSICS"),
            "thermos-vacuum-flask-triple-barrier": ("mech_thermos_vacuum", "THERMODYNAMICS"),
            "tesla-valve-one-way-no-moving-parts": ("mech_tesla_valve", "FLUID DYNAMICS"),
            "ice-skates-glide-nanolayer-physics": ("mech_ice_nanolayer", "SURFACE PHYSICS"),
            "quicksand-human-body-floats-myth": ("mech_quicksand_buoyancy", "FLUID MECHANICS"),
            "mariana-trench-steel-ball-36-min": ("mech_abyss_cannonball", "NOAA / OCEAN PHYSICS"),
            "power-line-bird-100kv-zero-shock": ("mech_powerline_bird", "IEEE / HIGH VOLTAGE"),
            "fold-paper-42-times-reaches-moon": ("mech_paper_moon_fold", "EXPONENTIAL MATH"),
            "coin-black-hole-pocket-earth-mass": ("mech_coin_blackhole", "GENERAL RELATIVITY"),
            "water-jet-cutter-mach-3-titanium": ("mech_waterjet_mach3", "SUPERSONIC FLUIDS"),
            "sleep-deprivation-72-hours-brain": ("mech_sleep_brain", "NIH / NEUROSCIENCE"),
            "cheetah-vs-f1-car-blink-test": ("mech_f1_blink_race", "FIA / BIOMECHANICS"),
            "gold-inside-earth-core-knee-deep": ("mech_earth_core_gold", "USGS / GEOPHYSICS"),
            "bullet-underwater-stops-3-meters": ("mech_water_bullet_drag", "HYDRODYNAMICS"),
            "glass-shatters-resonance-frequency": ("mech_acoustic_resonance", "ACOUSTIC PHYSICS"),
            "submarine-periscope-prism-optics": ("mech_periscope_prisms", "OPTICAL PHYSICS"),
            "parachute-vs-skydiver-terminal-speed": ("mech_parachute_drag", "AERODYNAMICS"),
        }
        base_v7_tid = re.sub(r"-(?:v\d+|part2(?:-\d+)?)$", "", tid)
        if base_v7_tid in v7_mech_map:
            bespoke_mode, source_credit = v7_mech_map[base_v7_tid]
            seq = [bespoke_mode, "split_blueprint_duel", bespoke_mode, "step_sequence_blueprint", bespoke_mode]
            layers = ["PRIMARY", "MECHANISM", "FAIL-SAFE"]
            stages = []
        elif any(k in blob for k in ("nasa", "space", "planet", "orbit", "mars", "venus", "moon", "psyche", "iss", "nemo", "gps", "star", "voyager", "rocket", "ariane")):
            source_credit = "NASA JPL / ESA"
            seq = ["orbital_relativity_sim", "split_blueprint_duel", "proportional_volume_scale", "orbital_relativity_sim", "exponential_scale_curve"]
            layers = ["SURFACE", "ORBIT", "DEEP SPACE"]
            stages = ["VELOCITY", "DRIFT", "CORRECTION"]
        elif any(k in blob for k in ("trench", "ocean", "titanic", "implosion", "deep", "borehole", "submarine")):
            source_credit = "NOAA / USGS"
            seq = ["depth_pressure_cutaway", "layered_cutaway", "split_blueprint_duel", "depth_pressure_cutaway", "waveform_stability_meter"]
            layers = ["SURFACE", "WATER COLUMN", "HULL LIMIT"]
            stages = ["DESCENT", "PRESSURE", "FAILURE"]
        elif any(k in blob for k in ("battery", "lithium", "transistor", "2nm", "euv", "touch")):
            source_credit = "IEEE / ASML"
            seq = ["layered_cutaway", "signal_flow_pipeline", "split_blueprint_duel", "layered_cutaway", "step_sequence_blueprint"]
            layers = ["OUTER LAYER", "ACTIVE GAP", "INNER SHIELD"]
            stages = ["STRESS", "CONTROL", "SAFETY"]
        elif any(k in blob for k in ("cable", "internet", "dns", "trading", "container", "shipping", "airline")):
            source_credit = "IEEE / TELEGEOGRAPHY"
            seq = ["signal_flow_pipeline", "split_blueprint_duel", "exponential_scale_curve", "signal_flow_pipeline", "step_sequence_blueprint"]
            layers = ["SOURCE", "CONDUIT", "CHOKEPOINT"]
            stages = ["ORIGIN", "ROUTING", "BOTTLENECK"]
        elif any(k in blob for k in ("grid", "50hz", "traffic", "slot", "dopamine", "casino", "near-miss")):
            source_credit = "IEEE / BEHAVIORAL LAB"
            seq = ["waveform_stability_meter", "step_sequence_blueprint", "split_blueprint_duel", "waveform_stability_meter", "exponential_scale_curve"]
            layers = ["INPUT", "THRESHOLD", "CASCADE"]
            stages = ["TRIGGER", "SPIKE", "LOCK-IN"]
        elif any(k in blob for k in ("gold", "dna", "cube", "teaspoon")):
            source_credit = "NATURE / WGC"
            seq = ["proportional_volume_scale", "split_blueprint_duel", "exponential_scale_curve", "proportional_volume_scale", "step_sequence_blueprint"]
            layers = ["UNIT", "DENSITY", "TOTAL MASS"]
            stages = ["EXTRACT", "COMPRESS", "SCALE"]
        elif pillar == "money_scale":
            source_credit = "FEDERAL RESERVE / WGC"
            seq = ["exponential_scale_curve", "split_blueprint_duel", "proportional_volume_scale", "exponential_scale_curve", "step_sequence_blueprint"]
            layers = ["BASELINE", "MULTIPLIER", "REALITY"]
            stages = ["INTUITION", "GROWTH", "SHOCK"]
        else:
            source_credit = "VELUM RESEARCH ARCHIVE"
            seq = ["step_sequence_blueprint", "split_blueprint_duel", "exponential_scale_curve", "waveform_stability_meter", "step_sequence_blueprint"]
            layers = ["SIGNAL", "MECHANISM", "LIMIT"]
            stages = ["CAUSE", "PROCESS", "OUTCOME"]

        # Hand-crafted 6-chapter editorial poster headlines for all 10 V7 physical mechanisms
        v7_headlines: Dict[str, List[Tuple[str, str, str, str]]] = {
            "elevator-freefall-wedge-brake": [
                ("THE MYTH", "CUT EVERY CABLE", "IT STILL WON'T FALL", "FALL"),
                ("REDUNDANCY", "8 STEEL ROPES", "1 HOLDS THE CAB", "HOLDS"),
                ("THE TRIGGER", "OVERSPEED WHEEL", "TRIPS AT +15%", "+15%"),
                ("THE SYSTEM", "ZERO ELECTRICITY", "PURE MECHANICAL LOCK", "LOCK"),
                ("THE TWIST", "STEEL WEDGES BITE", "STOPPED IN 0.12 SEC", "0.12"),
                ("CONCLUSION", "HEAVIER THE DROP", "HARDER IT GRIPS", "GRIPS"),
            ],
            "sr71-blackbird-fuel-leak-mach3": [
                ("THE PARADOX", "FASTEST JET EVER", "LEAKED ON PURPOSE", "PURPOSE"),
                ("COLD METAL", "TITANIUM PANELS", "LEFT WIDE OPEN", "OPEN"),
                ("MACH 3.2", "AIR FRICTION HITS", "315°C SKIN HEAT", "315°C"),
                ("EXPANSION", "THE FUSELAGE GROWS", "+8 CM IN MID-AIR", "+8"),
                ("THE SEAL", "HOT METAL EXPANDS", "EVERY GAP LOCKS", "LOCKS"),
                ("CONCLUSION", "LEAKED ON LAND", "SEALED AT MACH 3", "MACH"),
            ],
            "train-wheels-cone-steering-trick": [
                ("THE PARADOX", "10,000-TON TRAIN", "NO STEERING WHEEL", "STEERING"),
                ("THE SHAPE", "NOT FLAT STEEL", "A 1:20 CONE", "CONE"),
                ("RIGID AXLE", "BOTH WHEELS LOCKED", "EXACT SAME SPEED", "SPEED"),
                ("ON A CURVE", "OUTER WHEEL RIDES", "WIDER DIAMETER", "WIDER"),
                ("THE PHYSICS", "WIDER CIRCLE PULLS", "AROUND THE BEND", "BEND"),
                ("CONCLUSION", "PURE GEOMETRY", "STEERS EVERY TRAIN", "TRAIN"),
            ],
            "airplane-window-tiny-hole-secret": [
                ("THE MYSTERY", "EVERY PLANE WINDOW", "HAS A TINY HOLE", "HOLE"),
                ("CRUISE ALT", "MINUS 56 DEGREES", "OUTSIDE THE GLASS", "GLASS"),
                ("3 LAYERS", "NOT ONE PANE", "THREE ACRYLIC SHIELDS", "SHIELDS"),
                ("THE VALVE", "1.5MM BLEED HOLE", "ROUTES ALL PRESSURE", "PRESSURE"),
                ("FAIL-SAFE", "OUTER PANE CRACKS", "MIDDLE PANE HOLDS", "HOLDS"),
                ("CONCLUSION", "ONE TINY HOLE", "SAVES THE CABIN", "CABIN"),
            ],
            "volcano-trash-drop-explosion": [
                ("THE TEST", "DROP JUST 30 KG", "LAVA LAKE ERUPTS", "ERUPTS"),
                ("THE TRAP", "BENEATH THE CRUST", "1,100°C BASALT LAVA", "1,100°C"),
                ("THE IMPACT", "ONE SMALL BUNDLE", "PIERCES THE SKIN", "SKIN"),
                ("FLASH BOIL", "WATER EXPANDS", "1,600X INTO STEAM", "1,600X"),
                ("THE BLAST", "STEAM SHOCKWAVE", "BLOWS MOLTEN ROCK", "ROCK"),
                ("CONCLUSION", "30 KG OF WASTE", "CHAIN ERUPTION", "ERUPTION"),
            ],
            "bridge-metal-expansion-teeth": [
                ("THE CLUNK", "GIANT METAL TEETH", "ACROSS THE BRIDGE", "BRIDGE"),
                ("THE REASON", "SUMMER SUNLIGHT", "STRETCHES STEEL", "STEEL"),
                ("THERMAL SWING", "WINTER TO SUMMER", "+40 CM BRIDGE GROWTH", "+40"),
                ("THE DANGER", "WITHOUT THIS GAP", "THE DECK SNAPS UP", "SNAPS"),
                ("THE JOINT", "STEEL FINGERS", "MESH & ABSORB FORCE", "FORCE"),
                ("CONCLUSION", "SLIDES IN JULY", "OPENS IN JANUARY", "JANUARY"),
            ],
            "nuclear-submarine-25-years-underwater": [
                ("THE MACHINE", "UNDERWATER FOR", "25 YEARS STRAIGHT", "25"),
                ("POWER CORE", "SEALED NUCLEAR", "LIFETIME REACTOR", "REACTOR"),
                ("WATER & AIR", "SEAWATER SPLIT", "INTO INFINITE O2", "INFINITE"),
                ("THE MYSTERY", "ENDLESS FUEL & AIR", "WHY EVER SURFACE?", "SURFACE?"),
                ("THE TWIST", "ONE HUMAN LIMIT", "90 DAYS OF FOOD", "FOOD"),
                ("CONCLUSION", "25-YEAR MACHINE", "90-DAY PANTRY", "PANTRY"),
            ],
            "deep-sea-diver-pure-oxygen-toxic": [
                ("THE MYTH", "100% PURE OXYGEN", "DEADLY AT 6 METERS", "6"),
                ("THE TANK", "SCUBA TANKS HOLD", "REGULAR 21% AIR", "21%"),
                ("PRESSURE", "DEEP WATER PACKS", "MORE GAS PER BREATH", "BREATH"),
                ("THE LIMIT", "AT JUST 6 METERS", "O2 HITS 1.6 ATM", "1.6"),
                ("THE DANGER", "OXYGEN TURNS", "DEADLY NEUROTOXIN", "NEUROTOXIN"),
                ("CONCLUSION", "DEEP DIVERS CUT O2", "BELOW 10% HELIUM", "HELIUM"),
            ],
            "cargo-ship-250k-tons-float-physics": [
                ("THE PARADOX", "250,000 TONS OF STEEL", "FLOATS ON WATER", "FLOATS"),
                ("SOLID STEEL", "7.8X DENSER", "THAN OCEAN WATER", "WATER"),
                ("INSIDE HULL", "85% OF THE SHIP", "IS HOLLOW AIR", "AIR"),
                ("AVERAGE MASS", "OVERALL DENSITY", "DROPS TO 0.5 G/CM3", "0.5"),
                ("ARCHIMEDES", "DISPLACED WATER", "PUSHES STRAIGHT UP", "UP"),
                ("CONCLUSION", "SHAPED STEEL TRAPS", "AN OCEAN OF AIR", "AIR"),
            ],
            "spacesuit-vacuum-balloon-layers": [
                ("THE DANGER", "IN TOTAL VACUUM", "SUITS BALLOON RIGID", "RIGID"),
                ("PRESSURE", "NASA DROPS AIR", "TO 0.3 ATM PURE O2", "0.3"),
                ("THE BLADDER", "RUBBER ALONE", "STILL LOCKS ARMS", "ARMS"),
                ("THE SECRET", "WOVEN DACRON MESH", "LOCKS SUIT SHAPE", "SHAPE"),
                ("14 LAYERS", "SURVIVES 270°C", "SPACE TEMP SWINGS", "270°C"),
                ("CONCLUSION", "NOT A UNIFORM", "A WEARABLE SPACECRAFT", "SPACECRAFT"),
            ],
            "dam-arch-water-pressure-curve": [
                ("THE CURVE", "WHY GIANT DAMS", "BOW INTO THE WATER", "WATER"),
                ("DEPTH LOAD", "221M RESERVOIR", "PUSHES 22 ATM HARD", "22"),
                ("TAPER SHAPE", "200M THICK BASE", "14M TOP CREST", "14M"),
                ("ARCH TRICK", "OUTWARD THRUST", "TURNS SIDEWAYS", "SIDEWAYS"),
                ("THE ANCHOR", "CONCRETE WEDGES", "INTO CANYON ROCK", "ROCK"),
                ("CONCLUSION", "MORE WATER PUSH", "TIGHTER THE SEAL", "SEAL"),
            ],
            "bulletproof-glass-polycarbonate-layers": [
                ("THE MYTH", "BULLETPROOF GLASS", "SHATTERS ON PURPOSE", "PURPOSE"),
                ("850 M/S HIT", "OUTER HARD GLASS", "CRUSHES LEAD TIP", "TIP"),
                ("THE CORE", "SOFT POLYCARBONATE", "STRETCHES INWARD", "INWARD"),
                ("FORCE CONE", "IMPACT SPREADS", "OVER 14X AREA", "14X"),
                ("SPALL SHIELD", "INNER LAYER STOPS", "FLYING SPLINTERS", "SPLINTERS"),
                ("CONCLUSION", "BRITTLE BREAKS IT", "PLASTIC CATCHES IT", "CATCHES"),
            ],
            "helicopter-autorotation-engine-failure": [
                ("THE FEAR", "ENGINE DIES MID-AIR", "STILL WON'T DROP", "DROP"),
                ("THE CLUTCH", "FREEWHEEL UNIT", "FREES THE ROTOR", "ROTOR"),
                ("UPWARD AIR", "FALLING HELI FORCES", "AIR THROUGH BLADES", "BLADES"),
                ("STORED RPM", "AIRFLOW SPINS", "ROTOR LIKE A SEED", "SEED"),
                ("THE FLARE", "LAST-SECOND PITCH", "CUSHIONS TOUCHDOWN", "TOUCHDOWN"),
                ("CONCLUSION", "ZERO ENGINE POWER", "CONTROLLED LANDING", "LANDING"),
            ],
            "golf-ball-dimples-turbulence-drag": [
                ("THE PARADOX", "SMOOTH BALL FLIES", "HALF AS FAR", "FAR"),
                ("WAKE TRAP", "SMOOTH AIR PEELS", "CREATING 2X DRAG", "2X"),
                ("336 DIMPLES", "TINY CRATERS TRIP", "A TURBULENT SKIN", "SKIN"),
                ("FLOW HUGS", "AIR CLINGS BEHIND", "SHRINKING THE WAKE", "WAKE"),
                ("THE GAIN", "CARRY JUMPS FROM", "130 TO 260+ YARDS", "260+"),
                ("CONCLUSION", "PLANNED TURBULENCE", "CUTS DRAG IN HALF", "HALF"),
            ],
            "car-crumple-zone-impact-physics": [
                ("THE SHOCK", "OLD STEEL CARS", "HURT PASSENGERS", "PASSENGERS"),
                ("RIGID STOP", "0.02 SEC IMPACT", "SPIKES TO 85 G", "85"),
                ("FRONT RAILS", "ACCORDION METAL", "FOLDS ON PURPOSE", "PURPOSE"),
                ("6X LONGER", "0.12 SEC CRUSH", "SLASHES PEAK FORCE", "FORCE"),
                ("SAFETY CAGE", "RIGID CABIN CELL", "DROPS TO 17 G", "17"),
                ("CONCLUSION", "CAR BREAKS FIRST", "SO YOU SURVIVE", "SURVIVE"),
            ],
            "toilet-siphon-u-bend-trap": [
                ("THE BEND", "EVERY SINK HIDES", "AN S-SHAPED PIPE", "PIPE"),
                ("THE THREAT", "TOXIC SEWER GAS", "RISING FROM BELOW", "BELOW"),
                ("5 CM SEAL", "TRAPPED WATER", "FORMS AN AIRLOCK", "AIRLOCK"),
                ("THE FLUSH", "5 LITERS SPILLS", "OVER PIPE CREST", "CREST"),
                ("THE SIPHON", "GRAVITY SUCKS", "THE BOWL EMPTY", "EMPTY"),
                ("CONCLUSION", "ZERO MOVING PARTS", "PURE FLUID LOCK", "LOCK"),
            ],
            "microwave-mesh-door-faraday-cage": [
                ("THE MYSTERY", "DOOR HAS HOLES", "RADIATION STAYS IN", "STAYS"),
                ("THE WAVE", "12.2 CM LONG", "MICROWAVE ENERGY", "12.2"),
                ("THE SHIELD", "1 MM METAL HOLES", "ACT SOLID TO RF", "SOLID"),
                ("OPTICS", "500 NM LIGHT", "SLIPS RIGHT OUT", "LIGHT"),
                ("FARADAY", "99.9% REFLECTED", "BACK INTO FOOD", "99.9%"),
                ("CONCLUSION", "SIZE GAP TRAPS", "WAVES INSIDE", "WAVES"),
            ],
            "induction-stove-cold-glass-hot-pan": [
                ("THE TRICK", "BOILS WATER ON", "ICE-COLD GLASS", "COLD"),
                ("NO COIL", "COPPER RING", "FLIPS 24,000 HZ", "24,000"),
                ("EDDY HEAT", "MAGNETIC FIELD", "HEATS IRON DIRECT", "IRON"),
                ("85% POWER", "DOUBLE GAS FLAME", "EFFICIENCY", "85%"),
                ("SAFETY", "LIFT THE PAN", "HEAT STOPS INSTANT", "INSTANT"),
                ("CONCLUSION", "PAN BECOMES", "ITS OWN HEATER", "HEATER"),
            ],
            "noise-canceling-headphones-destructive-wave": [
                ("THE PARADOX", "ERASES NOISE", "USING MORE SOUND", "SOUND"),
                ("MIC ARRAY", "SAMPLES ROAR", "IN MICROSECONDS", "SAMPLES"),
                ("PHASE FLIP", "180° INVERTED", "ANTI-NOISE WAVE", "180°"),
                ("COLLISION", "+1 PLUS -1", "SUMS TO ZERO", "ZERO"),
                ("RESULT", "-30 DECIBELS", "CABIN SILENCE", "-30"),
                ("CONCLUSION", "OPPOSITE WAVES", "CREATE SILENCE", "SILENCE"),
            ],
            "thermos-vacuum-flask-triple-barrier": [
                ("THE QUESTION", "HOW DOES IT KNOW", "HOT VS COLD?", "KNOW"),
                ("WALL GAP", "OUTER-SPACE", "VACUUM LAYER", "VACUUM"),
                ("NO AIR", "ZERO CONDUCTION", "ZERO CONVECTION", "ZERO"),
                ("MIRROR", "SILVER SHIELD", "BOUNCES 95% IR", "95%"),
                ("ENDURANCE", "12H HOT COFFEE", "24H FROZEN ICE", "24H"),
                ("CONCLUSION", "BLOCKS ALL THREE", "MODES OF HEAT", "THREE"),
            ],
            "tesla-valve-one-way-no-moving-parts": [
                ("1920 PATENT", "NIKOLA TESLA", "UNBREAKABLE VALVE", "VALVE"),
                ("NO SPRINGS", "ZERO MOVING PARTS", "TO EVER JAM", "ZERO"),
                ("FORWARD", "FLUID GLIDES", "STRAIGHT THROUGH", "GLIDES"),
                ("REVERSE", "TEARDROP LOOPS", "COLLIDE HEAD-ON", "COLLIDE"),
                ("40X DRAG", "SELF-CANCELING", "VORTEX LOCK", "40X"),
                ("CONCLUSION", "PURE GEOMETRY", "REPLACES FLAPS", "FLAPS"),
            ],
            "ice-skates-glide-nanolayer-physics": [
                ("TEXTBOOK LIE", "BLADE PRESSURE", "DOESN'T MELT ICE", "MELT"),
                ("THE MATH", "SHIFT IS ONLY", "0.01 DEGREES", "0.01"),
                ("STILL SLICK", "EVEN AT MINUS", "30 CELSIUS", "30"),
                ("THE SKIN", "2 NANOMETER", "LIQUID MOLECULES", "2"),
                ("0.005 MU", "BALL-BEARING", "SURFACE ROLLERS", "0.005"),
                ("CONCLUSION", "YOU SURF A", "NANOMETER FILM", "FILM"),
            ],
        }

        chapter_tags = [
            "THE PARADOX",
            "THE PHYSICS",
            "THE MECHANISM",
            "THE LIMIT",
            "THE TWIST",
            "CONCLUSION",
        ]
        accents = ["amber", "cyan", "amber", "coral", "cyan", "mint"]
        total_ch = len(beats)
        debate = topic.get("debate_hook") or {}
        debate_q = str(debate.get("question") or f"WOULD YOU HAVE GUESSED {f0['value']}?").upper()
        debate_a = str(debate.get("option_a") or "MIND BLOWN").upper()
        debate_b = str(debate.get("option_b") or "ALREADY KNEW").upper()

        hook_stat = _trim_at_word_boundary(str(topic.get("shock_hook_stat", f0["value"])).upper(), 28)
        hook_sub = _trim_at_word_boundary(str(topic.get("hook_subtext", "HIDDEN SCALE")).replace("//", "").strip().upper(), 28)
        is_v7_sig = base_v7_tid in v7_mech_map
        custom_hl_list = v7_headlines.get(base_v7_tid)

        for idx, b in enumerate(beats):
            is_last = idx == total_ch - 1
            f_cur = facts[idx % len(facts)]
            f_nxt = facts[(idx + 1) % len(facts)]
            acc = accents[idx % len(accents)]

            if custom_hl_list:
                ch_tag, hl1, hl2, acc_word = custom_hl_list[min(idx, len(custom_hl_list) - 1)]
            else:
                ch_tag = chapter_tags[-1] if is_last else chapter_tags[min(idx, len(chapter_tags) - 2)]
                if idx == 0:
                    hl1 = hook_stat
                    hl2 = hook_sub or _trim_at_word_boundary(str(f0["label"]).upper(), 28)
                    acc_word = hl2.split()[-1] if hl2.split() else ""
                elif is_last:
                    hl1 = "THE REALITY"
                    hl2 = _trim_at_word_boundary(str(f0["value"]).upper(), 24)
                    acc_word = hl2.split()[0] if hl2.split() else ""
                else:
                    lbl_clean = _trim_at_word_boundary(str(f_cur["label"]).upper(), 26)
                    val_clean = _trim_at_word_boundary(str(f_cur["value"]).upper(), 24)
                    hl1 = lbl_clean
                    hl2 = f"REACHING {val_clean}" if len(f"REACHING {val_clean}") <= 26 else val_clean
                    acc_word = val_clean.split()[0] if val_clean.split() else ""

            # V9: NEVER betray the Ch1->Ch2 X-Ray wipe with boring text boxes!
            # All bespoke signature mechanisms stay inside the live escalating CAD cutaway across Ch 2..6!
            if is_v7_sig:
                mode = bespoke_mode
            else:
                mode = seq[0] if is_last else seq[idx % len(seq)]

            s_data: Dict[str, Any] = {
                "accent": acc,
                "scene_stage": 6 if is_last else (idx + 1),
                "metric_label": str(f_cur["label"]),
                "metric_value": str(f_cur["value"]),
                "sub_label": str(f_nxt["label"]),
                "sub_value": str(f_nxt["value"]),
                "left_label": str(f0["label"]) if idx % 2 == 0 else str(f2["label"]),
                "left_value": str(f0["value"]) if idx % 2 == 0 else str(f2["value"]),
                "right_label": str(f1["label"]) if idx % 2 == 0 else str(f3["label"]),
                "right_value": str(f1["value"]) if idx % 2 == 0 else str(f3["value"]),
                "callout": str(f_cur["value"]) if idx > 0 else _trim_at_word_boundary(str(f0["label"]).upper(), 22),
                "center_metric": str(f_cur["value"]),
                "center_label": _trim_at_word_boundary(str(f_cur["label"]).upper(), 16),
                "planet_label": "EARTH",
                "orbiter_label": _trim_at_word_boundary(str(f_nxt["label"]).upper(), 18),
                "layers": layers,
                "stages": stages,
                "nodes": [
                    (_trim_at_word_boundary(str(f0["label"]).upper(), 16), str(f0["value"])),
                    (_trim_at_word_boundary(str(f1["label"]).upper(), 16), str(f1["value"])),
                    (_trim_at_word_boundary(str(f2["label"]).upper(), 16), str(f2["value"])),
                ],
                "question": debate_q,
                "option_a": debate_a,
                "option_b": debate_b,
            }

            b["visual_type"] = "v6_schematic"
            b["schematic_mode"] = mode
            b["schematic_data"] = s_data
            b["chapter_num"] = idx + 1
            b["total_chapters"] = total_ch
            b["chapter_tag"] = ch_tag
            b["headline_line1"] = hl1
            b["headline_line2"] = hl2
            b["accent_word"] = acc_word
            b["source_credit"] = source_credit

    def _enrich_v10_cinema_beats(
        self, normalized_beats: List[Dict[str, Any]], topic: Dict[str, Any]
    ) -> None:
        """VELUM V12 X-Ray Cinema: Full-screen 4K real video + Beat-2 60fps Frosted X-Ray Simulation + Climax Sub/Poll."""
        raw_queries = [str(q).strip() for q in topic.get("visual_queries", []) if str(q).strip()]
        primary_kw = str(topic.get("primary_keyword", "science technology documentary")).strip()
        if not raw_queries:
            raw_queries = [primary_kw]
        facts = list(topic.get("key_facts", []))
        pillar = str(topic.get("pillar", "science_anomalies"))
        accent = {
            "money_scale": "amber",
            "hidden_tech": "cyan",
            "science_anomalies": "coral",
            "mind_glitches": "mint",
        }.get(pillar, "amber")
        motions = ["zoom_in", "pan_right", "zoom_out", "pan_left", "drift_up", "diag_push", "drift_down"]
        verified_urls = [str(u).strip() for u in (topic.get("verified_media_urls") or []) if str(u).strip()]
        n_total = len(normalized_beats)

        v12_mech_lookup = {
            "elevator-freefall-wedge-brake": "mech_elevator_brake",
            "survival-rule-falling-elevator-lie": "mech_elevator_brake",
            "sr71-blackbird-fuel-leak-mach3": "mech_sr71_blackbird",
            "train-wheels-cone-steering-trick": "mech_train_wheel_cone",
            "airplane-window-tiny-hole-secret": "mech_airplane_window",
            "volcano-trash-drop-explosion": "mech_volcano_eruption",
            "bridge-metal-expansion-teeth": "mech_bridge_teeth",
            "nuclear-submarine-25-years-underwater": "mech_nuclear_sub",
            "deep-sea-diver-pure-oxygen-toxic": "mech_diver_oxygen",
            "deadliest-depth-free-dive-limit": "mech_diver_oxygen",
            "deepest-pool-60m-sunken-city-fear": "mech_diver_oxygen",
            "cargo-ship-250k-tons-float-physics": "mech_cargo_ship",
            "titanic-vs-modern-cruise-ship-shock": "mech_cargo_ship",
            "spacesuit-vacuum-balloon-layers": "mech_spacesuit_layers",
            "dam-arch-water-pressure-curve": "mech_dam_arch",
            "bulletproof-glass-polycarbonate-layers": "mech_bulletproof_glass",
            "helicopter-autorotation-engine-failure": "mech_helicopter_autorotation",
            "golf-ball-dimples-turbulence-drag": "mech_golf_dimples",
            "car-crumple-zone-impact-physics": "mech_crumple_zone",
            "toilet-siphon-u-bend-trap": "mech_siphon_trap",
            "microwave-mesh-door-faraday-cage": "mech_microwave_faraday",
            "induction-stove-cold-glass-hot-pan": "mech_induction_eddy",
            "noise-canceling-headphones-destructive-wave": "mech_noise_cancel_wave",
            "thermos-vacuum-flask-triple-barrier": "mech_thermos_vacuum",
            "tesla-valve-one-way-no-moving-parts": "mech_tesla_valve",
            "ice-skates-glide-nanolayer-physics": "mech_ice_nanolayer",
            "quicksand-human-body-floats-myth": "mech_quicksand_buoyancy",
            "mariana-trench-steel-ball-36-min": "mech_abyss_cannonball",
            "deepest-hole-mariana-everest-scale": "mech_abyss_cannonball",
            "power-line-bird-100kv-zero-shock": "mech_powerline_bird",
            "fold-paper-42-times-reaches-moon": "mech_paper_moon_fold",
            "compound-penny-vs-million-trap": "mech_paper_moon_fold",
            "coin-black-hole-pocket-earth-mass": "mech_coin_blackhole",
            "water-jet-cutter-mach-3-titanium": "mech_waterjet_mach3",
            "sleep-deprivation-72-hours-brain": "mech_sleep_brain",
            "cheetah-vs-f1-car-blink-test": "mech_f1_blink_race",
            "gold-inside-earth-core-knee-deep": "mech_earth_core_gold",
            "bullet-underwater-stops-3-meters": "mech_water_bullet_drag",
            "glass-shatters-resonance-frequency": "mech_acoustic_resonance",
            "submarine-periscope-prism-optics": "mech_periscope_prisms",
            "parachute-vs-skydiver-terminal-speed": "mech_parachute_drag",
        }
        base_tid = re.sub(r"-(?:v\d+|part2(?:-\d+)?)$", "", str(topic.get("topic_id", "")).lower())
        mech_key = v12_mech_lookup.get(base_tid, "mech_universal_xray")
        # VELUM V13 Zero-Clutter Raw Cinema: 2D Pillow X-Ray cutaways disabled on Shorts (full-screen 4K real cinema wins 3x likes!)
        xray_idx = -1

        f0 = facts[0] if len(facts) > 0 else {"label": "BASELINE", "value": "1X"}
        f1 = facts[1] if len(facts) > 1 else f0
        f2 = facts[2] if len(facts) > 2 else f1
        f3 = facts[3] if len(facts) > 3 else f2

        debate = topic.get("debate_hook") or {}
        opt_a = str(debate.get("option_a") or "YES").strip()
        opt_b = str(debate.get("option_b") or "NO").strip()
        debate_pill = str(debate.get("pill") or "").strip()
        if not debate_pill and opt_a and opt_b:
            debate_pill = f"{opt_a} OR {opt_b}? · COMMENT"
        if not debate_pill:
            debate_pill = "DID YOU KNOW THIS? · YES / NO"
        debate_pill = re.sub(r"\s*-+>\s*", " · ", debate_pill)

        # V14 Narrative HUD: show sleek animated scale-meter badge on 2 earned peak beats (Beats 2 & 4 on 6-beat stories)
        stat_beats = {2: 0, 4: 1} if n_total >= 6 else ({2: 0} if n_total >= 4 else {1: 0})
        for idx, b in enumerate(normalized_beats):
            is_xray = idx == xray_idx
            b["visual_type"] = "photo_grade"
            b["visual_query"] = raw_queries[idx % len(raw_queries)]
            b["topic_visual_queries"] = raw_queries
            if verified_urls:
                b["verified_media_url"] = verified_urls[idx % len(verified_urls)]
                b["topic_verified_urls"] = verified_urls
            b["camera_motion"] = motions[idx % len(motions)]
            b["v10_accent"] = accent
            b["v11_debate_prompt"] = debate_pill
            b["v12_option_a"] = opt_a
            b["v12_option_b"] = opt_b
            b["v12_xray_mode"] = False
            b["v12_subscribe_beat"] = False
            b["v12_poll_beat"] = False
            b["v12_mech_key"] = mech_key if is_xray else ""
            b["v12_mech_data"] = (
                {
                    "metric_label": str(f0.get("label", "KEY METRIC")),
                    "metric_value": str(f0.get("value", "")),
                    "sub_label": str(f1.get("label", "THRESHOLD")),
                    "sub_value": str(f1.get("value", "")),
                }
                if is_xray
                else {}
            )
            b["is_twist_beat"] = n_total >= 5 and idx == (n_total - 2)
            if is_xray:
                b["sfx"] = "xray_scan"
            elif idx == 0 or b["is_twist_beat"]:
                b["sfx"] = "sub_boom"
            elif idx % 2 == 1:
                b["sfx"] = "whoosh"
            else:
                b["sfx"] = "tick"

            if not is_xray and not b["v12_poll_beat"] and idx in stat_beats and facts:
                f_obj = facts[stat_beats[idx] % len(facts)]
                b["v10_show_stat"] = True
                b["v10_stat_metric"] = str(f_obj.get("value", "")).strip()
                b["v10_stat_label"] = str(f_obj.get("label", "")).strip()
            else:
                b["v10_show_stat"] = False
                b["v10_stat_metric"] = ""
                b["v10_stat_label"] = ""

    def generate_script(self, topic: Dict[str, Any], fmt: str = "shorts") -> Dict[str, Any]:
        """Generate a validated scene-by-scene script for 'shorts' (9:16) or 'longform' (16:9)."""
        beats: Optional[List[Dict[str, Any]]] = None

        if self.llm.is_available:
            system_prompt = load_prompt("retention_script.md")
            viewer_note = (
                "This topic was suggested by a viewer in our comments. "
                "Open Beat 0 cleanly with 'A viewer asked us to break this down.'\n"
                if topic.get("is_viewer_requested")
                else ""
            )
            user_prompt = (
                f"Format: {fmt}\n"
                f"Target beats: {'5 ultra-tight beats (STRICTLY 48-56 words total, ~17s, standalone cold-scroll hook — NEVER say Part 2 or Subscribe)' if fmt == 'shorts' else '40 to 55 beats (~3 min)'}.\n"
                f"{viewer_note}"
                f"Primary keyword (MUST be spoken within first 15 seconds): {topic['primary_keyword']}\n"
                f"Topic Blueprint:\n{json.dumps(topic, ensure_ascii=False)}"
            )
            llm_script = self.llm.complete_json(system_prompt, user_prompt, temperature=0.6)
            if llm_script and isinstance(llm_script.get("beats"), list) and len(llm_script["beats"]) >= 6:
                beats = llm_script["beats"]

        if not beats:
            beats = _topic_specific_beats(topic, fmt)

        normalized_beats: List[Dict[str, Any]] = []
        total_beats = len(beats)
        for idx, raw in enumerate(beats):
            narration = self._sanitize_anti_slop(str(raw.get("narration", "")))
            if not narration:
                continue
            words = max(1, len(narration.split()))
            est_dur = max(1.6, min(2.5, round(words / 3.1, 2)))
            normalized_beats.append(
                {
                    "index": idx + 1,
                    "target_duration": est_dur,
                    "narration": narration,
                    "visual_type": raw.get("visual_type", "data_plate" if idx % 2 == 0 else "photo_grade"),
                    "plate_mode": raw.get("plate_mode", "metric_hero"),
                    "plate_data": raw.get("plate_data", {}),
                    "visual_query": raw.get("visual_query", topic["primary_keyword"]),
                    "hud_tag": str(raw.get("hud_tag", f"VELUM // {idx + 1:02d}")).upper(),
                    "hud_metric": str(raw.get("hud_metric", topic["shock_hook_stat"])).upper(),
                    "hud_delta": str(raw.get("hud_delta", f"{int((idx + 1) / total_beats * 100)}%")).upper(),
                    "hud_progress": round((idx + 1) / max(total_beats, 1), 3),
                    "sfx": raw.get("sfx", "sub_boom" if idx == 0 else ("whoosh" if idx % 3 == 0 else "tick")),
                    "camera_motion": raw.get(
                        "camera_motion",
                        ["zoom_in", "pan_right", "zoom_out", "pan_left", "drift_up"][idx % 5],
                    ),
                    "chapter_index": raw.get("chapter_index"),
                    "chapter_title": raw.get("chapter_title", ""),
                    "v10_chapter_badge": raw.get("v10_chapter_badge", ""),
                    "v10_show_stat": bool(raw.get("v10_show_stat", False)),
                    "v10_stat_metric": str(raw.get("v10_stat_metric", "")),
                    "v10_stat_label": str(raw.get("v10_stat_label", "")),
                    "v10_accent": str(raw.get("v10_accent", "amber")),
                }
            )

        # Seamlessly add Viewer-Request or Part-2 continuity hook before enforcing word budget so count never bloats
        self._apply_viewer_request_hook(normalized_beats, topic)
        self._apply_part2_continuity_hook(normalized_beats, topic)

        base_tid_check = re.sub(r"-(?:v\d+|part2(?:-\d+)?)$", "", str(topic.get("topic_id", "")))
        is_curated_six_beat = base_tid_check in TOPIC_STORY_ARCS and len(normalized_beats) <= 6
        if fmt == "shorts" and not is_curated_six_beat:
            normalized_beats = self._enforce_shorts_word_budget(normalized_beats, topic)

        vseo_ok = self._verify_vseo_first_15s(normalized_beats, topic["primary_keyword"])
        if not vseo_ok and len(normalized_beats) >= 2 and not is_curated_six_beat:
            clean_kw = re.sub(r"^(?:why|how|what happens if you)\s+", "", topic["primary_keyword"], flags=re.IGNORECASE).strip()
            normalized_beats[1]["narration"] = (
                f"Look closely at {clean_kw} — the real physical mechanism behind it is completely counterintuitive."
            )
            if fmt == "shorts":
                normalized_beats = self._enforce_shorts_word_budget(normalized_beats, topic)
            vseo_ok = self._verify_vseo_first_15s(normalized_beats, topic["primary_keyword"])

        if fmt == "shorts":
            self._enrich_v10_cinema_beats(normalized_beats, topic)
        else:
            # Ensure every long-form Mega Documentary beat is full-screen V10 cinema
            for b in normalized_beats:
                b["visual_type"] = "photo_grade"

        full_narration = " ".join(b["narration"] for b in normalized_beats)
        script_payload = {
            "format": fmt,
            "v10_cinema_mode": True,
            "v6_schematic_mode": False,
            "is_mega_documentary": fmt == "longform",
            "episode_num": int(topic.get("episode_num", 9)),
            "topic_id": topic["topic_id"],
            "pillar": topic["pillar"],
            "primary_keyword": topic["primary_keyword"],
            "hook_stat_text": topic["shock_hook_stat"],
            "hook_subtext": topic.get("hook_subtext", "VELUM ARCHIVE TELEMETRY"),
            "is_part2_followup": bool(topic.get("is_part2_followup", False)),
            "is_viewer_requested": bool(topic.get("is_viewer_requested", False)),
            "part2_reference_title": str(topic.get("part2_reference_title", "")),
            "vseo_verified_under_15s": vseo_ok,
            "full_narration": full_narration,
            "word_count": len(full_narration.split()),
            "beats": normalized_beats,
        }
        logger.info(
            "Script generated: %s | format=%s | beats=%d | words=%d | part2=%s | viewer=%s | VSEO<15s=%s",
            topic["topic_id"],
            fmt,
            len(normalized_beats),
            script_payload["word_count"],
            script_payload["is_part2_followup"],
            script_payload["is_viewer_requested"],
            vseo_ok,
        )
        return script_payload
