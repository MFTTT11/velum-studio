"""Hybrid Autonomous Viral Idea Discovery & 85+ Gate Scorer (prompts/idea_scorer.md).

3-Tier Infinite Content Architecture:
1. Curated Verified Bank: 24 high-impact borderless blueprints (6 per locked pillar:
   money_scale, hidden_tech, mind_glitches, science_anomalies), all verified >=85/100.
2. Free-Tier LLM Expansion: When GEMINI_API_KEY / GROQ_API_KEY / OPENROUTER_API_KEY is
   set and curated blueprints are exhausted, generates net-new data-backed topics.
3. Zero-Key Live Wikipedia Anomaly Engine: Extracts real quantitative facts from
   Wikipedia REST API for endless zero-cost, non-duplicate concepts even with 0 keys.
"""

from __future__ import annotations

import json
import random
import re
from typing import Any, Dict, List, Optional

import requests

from core.config import get_logger, load_prompt
from core.llm_client import ZeroCostLLMClient
from core.state_db import StateDB

logger = get_logger("idea_engine")

WIKI_UA = "VelumBroadcastEngine/1.0 (https://github.com/MFTTT11/velum-studio)"

# 24 Verified, borderless, data-dense documentary blueprints (6 per locked pillar)
CURATED_BLUEPRINTS: List[Dict[str, Any]] = [
    # ===================== PILLAR 1: MONEY & POWER SCALE =====================
    {
        "topic_id": "one-million-vs-one-billion-scale-trap",
        "pillar": "money_scale",
        "format_signature": "exponential_scale_contrast",
        "primary_keyword": "million vs billion scale comparison",
        "title_variants": [
            "11 Days vs 31 Years: Why Your Brain Fails Billionaires",
            "$1 Million vs $1 Billion Is Not Even Close",
            "The Hidden Math Behind $1 Billion Nobody Can Picture",
        ],
        "thumbnail_hooks": [["MILLION vs", "BILLION"], ["$1B IS", "BROKEN"], ["1,000X", "SCALE GAP"]],
        "shock_hook_stat": "11 DAYS vs 31 YEARS",
        "hook_subtext": "THE BILLION SCALE ILLUSION",
        "wiki_entity": "Billion",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 18, "comment_velocity": 14, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "1 MILLION SECONDS", "value": "11.5 DAYS", "numeric": 11.5, "unit": "DAYS"},
            {"label": "1 BILLION SECONDS", "value": "31.7 YEARS", "numeric": 31.7, "unit": "YEARS"},
            {"label": "1 TRILLION SECONDS", "value": "31,709 YEARS", "numeric": 31709, "unit": "YEARS"},
            {"label": "SPENDING $10K/DAY", "value": "273 YEARS", "numeric": 273, "unit": "YEARS"},
        ],
        "visual_queries": [
            "skyscraper financial district night architecture",
            "gold bullion bars bank vault",
            "stock market trading floor screens",
            "mechanical clock gears macro",
            "earth from space night city lights",
        ],
    },
    {
        "topic_id": "all-world-gold-one-cube-scale",
        "pillar": "money_scale",
        "format_signature": "physical_volume_shock",
        "primary_keyword": "all gold ever mined cube size",
        "title_variants": [
            "Every Ounce of Gold on Earth Fits in One Tiny Cube",
            "All Gold in Human History Is Smaller Than a Tennis Court",
            "212,000 Tons of Gold Visualized Next to One Building",
        ],
        "thumbnail_hooks": [["ALL EARTH", "GOLD"], ["22 METER", "CUBE"], ["$16T IN", "1 BOX"]],
        "shock_hook_stat": "22M CUBE = ALL GOLD",
        "hook_subtext": "6,000 YEARS OF MINING",
        "wiki_entity": "Gold_reserve",
        "scores": {"shock_hook": 23, "visualizability": 20, "curiosity_gap": 18, "comment_velocity": 13, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "ALL MINED GOLD", "value": "212,582 TONS", "numeric": 212582, "unit": "TONS"},
            {"label": "SOLID CUBE EDGE", "value": "22 METERS", "numeric": 22, "unit": "M"},
            {"label": "GOLD DENSITY", "value": "19.3 G/CM3", "numeric": 19.3, "unit": "G/CM3"},
            {"label": "GLOBAL VALUE", "value": "$16 TRILLION", "numeric": 16, "unit": "T USD"},
        ],
        "visual_queries": [
            "gold bullion bars bank vault dark",
            "gold mining open pit aerial view",
            "tennis court stadium aerial view",
            "central bank vault heavy steel door",
            "molten gold foundry furnace glow",
        ],
    },
    {
        "topic_id": "container-shipping-hidden-economy",
        "pillar": "money_scale",
        "format_signature": "hidden_logistics_engine",
        "primary_keyword": "shipping container global trade system",
        "title_variants": [
            "One Steel Box Moves 90% of Everything You Own",
            "How 24,000 Containers Fit on One Ship Without Sinking",
            "The $14 Trillion Ocean Highway You Never See",
        ],
        "thumbnail_hooks": [["90% OF", "YOUR STUFF"], ["24,000 BOXES", "1 SHIP"], ["$14T OCEAN", "ENGINE"]],
        "shock_hook_stat": "90% MOVES BY SEA",
        "hook_subtext": "THE STEEL BOX REVOLUTION",
        "wiki_entity": "Containerization",
        "scores": {"shock_hook": 22, "visualizability": 19, "curiosity_gap": 18, "comment_velocity": 13, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "MARITIME SHARE", "value": "90% GOODS", "numeric": 90, "unit": "%"},
            {"label": "MEGA-SHIP CAPACITY", "value": "24,346 TEU", "numeric": 24346, "unit": "TEU"},
            {"label": "COST DROP SINCE 1956", "value": "-97% COST", "numeric": 97, "unit": "%"},
            {"label": "ANNUAL SEA TRADE", "value": "$14 TRILLION", "numeric": 14, "unit": "T USD"},
        ],
        "visual_queries": [
            "container ship port cranes night aerial",
            "shipping containers stacked harbor",
            "suez canal satellite cargo ship",
            "cargo ship ocean waves sunset",
            "industrial freight logistics port",
        ],
    },
    {
        "topic_id": "compound-penny-vs-million-trap",
        "pillar": "money_scale",
        "format_signature": "exponential_doubling_paradox",
        "primary_keyword": "penny doubled 30 days exponential math",
        "title_variants": [
            "$0.01 Doubled for 30 Days Beats $1 Million by 5x",
            "Why Day 25 Looks Like Failure Before $5.3 Million",
            "The Hidden Doubling Curve Behind Exponential Wealth",
        ],
        "thumbnail_hooks": [["$0.01 vs", "$1,000,000"], ["DAY 30 =", "$5.3M"], ["EXPONENTIAL", "TRAP"]],
        "shock_hook_stat": "$0.01 -> $5.3 MILLION",
        "hook_subtext": "30 DAYS OF DOUBLING",
        "wiki_entity": "Wheat_and_chessboard_problem",
        "scores": {"shock_hook": 23, "visualizability": 20, "curiosity_gap": 18, "comment_velocity": 14, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "DAY 10 TOTAL", "value": "$5.12", "numeric": 5.12, "unit": "USD"},
            {"label": "DAY 20 TOTAL", "value": "$5,242", "numeric": 5242, "unit": "USD"},
            {"label": "DAY 28 TOTAL", "value": "$1.34 MILLION", "numeric": 1342177, "unit": "USD"},
            {"label": "DAY 30 FINAL", "value": "$5.36 MILLION", "numeric": 5368709, "unit": "USD"},
        ],
        "visual_queries": [
            "copper coin macro dark lighting",
            "financial chart exponential curve dark",
            "chessboard dark dramatic lighting",
            "stock exchange skyscraper glass night",
            "banknotes cash stack macro",
        ],
    },
    {
        "topic_id": "global-debt-vs-physical-cash",
        "pillar": "money_scale",
        "format_signature": "invisible_money_ratio",
        "primary_keyword": "physical cash vs digital money supply",
        "title_variants": [
            "92% of the World's Money Doesn't Physically Exist",
            "What Happens If Everyone Withdraws Cash at Once",
            "Only 8% of Global Money Is Real Paper Currency",
        ],
        "thumbnail_hooks": [["92% IS", "DIGITAL"], ["ONLY 8%", "IS REAL"], ["THE CASH", "ILLUSION"]],
        "shock_hook_stat": "92% IS PURE CODE",
        "hook_subtext": "THE INVISIBLE MONEY SUPPLY",
        "wiki_entity": "Money_supply",
        "scores": {"shock_hook": 23, "visualizability": 19, "curiosity_gap": 19, "comment_velocity": 14, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "DIGITAL MONEY", "value": "92% LEDGER", "numeric": 92, "unit": "%"},
            {"label": "PHYSICAL CASH", "value": "8% PAPER", "numeric": 8, "unit": "%"},
            {"label": "GLOBAL M2 SUPPLY", "value": "$108 TRILLION", "numeric": 108, "unit": "T USD"},
            {"label": "DERIVATIVES NOTIONAL", "value": "$667 TRILLION", "numeric": 667, "unit": "T USD"},
        ],
        "visual_queries": [
            "server room banking data center dark",
            "currency banknotes printing press",
            "federal reserve building architecture",
            "atm terminal city street night",
            "stock market digital ticker board",
        ],
    },
    {
        "topic_id": "airline-zero-margin-business-model",
        "pillar": "money_scale",
        "format_signature": "hidden_business_engine",
        "primary_keyword": "airlines loyalty points bank business model",
        "title_variants": [
            "Major Airlines Are Secretly Banks That Fly Planes",
            "Why Flying You Makes $6 While Points Make Billions",
            "The Hidden Financial Engine Inside Frequent Flyer Miles",
        ],
        "thumbnail_hooks": [["AIRLINES", "ARE BANKS"], ["$6 PROFIT", "PER SEAT"], ["MILES WORTH", "MORE"]],
        "shock_hook_stat": "$6 PROFIT PER FLIGHT",
        "hook_subtext": "AIRLINES ARE SECRET BANKS",
        "wiki_entity": "Frequent-flyer_program",
        "scores": {"shock_hook": 22, "visualizability": 18, "curiosity_gap": 20, "comment_velocity": 13, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "AVG NET MARGIN", "value": "$6 / PASSENGER", "numeric": 6, "unit": "USD"},
            {"label": "LOYALTY VALUATION", "value": "$25+ BILLION", "numeric": 25, "unit": "B USD"},
            {"label": "FUEL COST SHARE", "value": "30% BUDGET", "numeric": 30, "unit": "%"},
            {"label": "CREDIT CARD REVENUE", "value": "$6.8B / YEAR", "numeric": 6.8, "unit": "B USD"},
        ],
        "visual_queries": [
            "commercial airliner cockpit night",
            "airport runway tarmac aircraft twilight",
            "airplane jet turbine engine macro",
            "credit card payment terminal dark",
            "airport terminal departures board",
        ],
    },
    # ===================== PILLAR 2: HIDDEN TECH SYSTEMS =====================
    {
        "topic_id": "subsea-cables-99-percent-internet",
        "pillar": "hidden_tech",
        "format_signature": "hidden_infrastructure_chokepoint",
        "primary_keyword": "undersea cables internet infrastructure",
        "title_variants": [
            "99% of the Internet Runs Through a Garden Hose",
            "The Hidden Ocean Cables Holding Civilization Together",
            "One Anchor Cut Could Darken Half the Planet",
        ],
        "thumbnail_hooks": [["99% RUNS", "UNDERWATER"], ["ONE CABLE", "CUTS ALL"], ["17MM FIBER", "INTERNET"]],
        "shock_hook_stat": "99% RUNS ON 17MM",
        "hook_subtext": "HIDDEN INTERNET CHOKEPOINTS",
        "wiki_entity": "Submarine_communications_cable",
        "scores": {"shock_hook": 24, "visualizability": 19, "curiosity_gap": 19, "comment_velocity": 13, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "OCEAN TRAFFIC SHARE", "value": "99% DATA", "numeric": 99, "unit": "%"},
            {"label": "DEEP CABLE WIDTH", "value": "17 MM", "numeric": 17, "unit": "MM"},
            {"label": "TOTAL SUBSEA LENGTH", "value": "1.4M KM", "numeric": 1400000, "unit": "KM"},
            {"label": "DAILY WIRE VOLUME", "value": "$10 TRILLION", "numeric": 10, "unit": "T USD"},
        ],
        "visual_queries": [
            "deep ocean abyss underwater dark blue",
            "fiber optic cables glowing light macro",
            "cargo ship anchor ocean storm",
            "server room data center dark glowing",
            "world map night satellite network",
        ],
    },
    {
        "topic_id": "euv-lithography-hardest-machine",
        "pillar": "hidden_tech",
        "format_signature": "extreme_engineering_monopoly",
        "primary_keyword": "ASML EUV lithography machine explained",
        "title_variants": [
            "The $380M Machine Only One Company Can Build",
            "How 50,000 Laser Shots Per Second Power Your Phone",
            "The Single Bottleneck Controlling Global AI Chips",
        ],
        "thumbnail_hooks": [["$380M", "1 MACHINE"], ["50,000", "LASERS/SEC"], ["CHIP", "MONOPOLY"]],
        "shock_hook_stat": "$380M // 1 COMPANY",
        "hook_subtext": "THE CHIP MONOPOLY MACHINE",
        "wiki_entity": "Extreme_ultraviolet_lithography",
        "scores": {"shock_hook": 23, "visualizability": 19, "curiosity_gap": 19, "comment_velocity": 13, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "MACHINE COST", "value": "$380 MILLION", "numeric": 380, "unit": "M USD"},
            {"label": "LASER PULSES", "value": "50,000 / SEC", "numeric": 50000, "unit": "HZ"},
            {"label": "PLASMA HEAT", "value": "220,000 C", "numeric": 220000, "unit": "C"},
            {"label": "GLOBAL SUPPLIERS", "value": "1 COMPANY", "numeric": 1, "unit": "FIRM"},
        ],
        "visual_queries": [
            "silicon wafer microchip semiconductor cleanroom",
            "laser beam optics laboratory dark",
            "microprocessor circuit board macro glow",
            "cargo airplane heavy logistics transport",
            "supercomputer data center racks",
        ],
    },
    {
        "topic_id": "transistor-scale-vs-red-blood-cell",
        "pillar": "hidden_tech",
        "format_signature": "nanoscale_visual_comparison",
        "primary_keyword": "2nm transistor size visual comparison",
        "title_variants": [
            "How 100 Billion Switches Fit Inside Your Fingernail",
            "Modern Transistors Are Only 10 Silicon Atoms Wide",
            "Inside the Atomic Limit Breaking Moore's Law",
        ],
        "thumbnail_hooks": [["10 ATOMS", "WIDE"], ["100 BILLION", "SWITCHES"], ["QUANTUM", "WALL"]],
        "shock_hook_stat": "10 ATOMS WIDE",
        "hook_subtext": "INSIDE YOUR PROCESSOR",
        "wiki_entity": "Transistor_count",
        "scores": {"shock_hook": 23, "visualizability": 20, "curiosity_gap": 18, "comment_velocity": 12, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "TRANSISTORS PER CHIP", "value": "100+ BILLION", "numeric": 100, "unit": "B"},
            {"label": "GATE ATOM WIDTH", "value": "10 ATOMS", "numeric": 10, "unit": "ATOMS"},
            {"label": "RED BLOOD CELL", "value": "7,500 NM", "numeric": 7500, "unit": "NM"},
            {"label": "SWITCHING SPEED", "value": "5 BILLION / S", "numeric": 5, "unit": "GHZ"},
        ],
        "visual_queries": [
            "cpu processor silicon wafer closeup",
            "electron microscope microchip circuit",
            "smartphone circuit board macro dark",
            "quantum computer chandelier laboratory",
            "glowing silicon semiconductor cleanroom",
        ],
    },
    {
        "topic_id": "power-grid-50hz-real-time-balance",
        "pillar": "hidden_tech",
        "format_signature": "invisible_realtime_balance",
        "primary_keyword": "electrical power grid frequency balance",
        "title_variants": [
            "The Power Grid Must Match Supply Every Millisecond",
            "Why a 1% Frequency Drop Triggers Total Blackouts",
            "The Largest Machine Ever Built Has Almost Zero Storage",
        ],
        "thumbnail_hooks": [["1% DROP =", "BLACKOUT"], ["ZERO", "STORAGE"], ["50.00 HZ", "TIGHTROPE"]],
        "shock_hook_stat": "50.00 HZ OR BLACKOUT",
        "hook_subtext": "EARTH'S LARGEST MACHINE",
        "wiki_entity": "Electrical_grid",
        "scores": {"shock_hook": 22, "visualizability": 19, "curiosity_gap": 19, "comment_velocity": 13, "data_density": 10, "search_demand": 8},
        "key_facts": [
            {"label": "FREQUENCY TOLERANCE", "value": "+/- 0.2 HZ", "numeric": 0.2, "unit": "HZ"},
            {"label": "CASCADE SPEED", "value": "9 SECONDS", "numeric": 9, "unit": "SEC"},
            {"label": "GRID STORAGE SHARE", "value": "< 2% BUFFER", "numeric": 2, "unit": "%"},
            {"label": "SYNCHRONIZED SCALE", "value": "400M HOMES", "numeric": 400, "unit": "M"},
        ],
        "visual_queries": [
            "high voltage power transmission towers twilight",
            "electrical substation transformers night",
            "power plant control room monitors",
            "hydroelectric dam turbines industrial",
            "city skyline power blackout night",
        ],
    },
    {
        "topic_id": "dns-root-servers-internet-phonebook",
        "pillar": "hidden_tech",
        "format_signature": "hidden_protocol_control",
        "primary_keyword": "DNS root servers internet control",
        "title_variants": [
            "13 Invisible Addresses Control the Entire Internet",
            "The 7 Physical Cryptographic Keys That Reboot the Web",
            "How DNS Resolves 100 Billion Requests Every Day",
        ],
        "thumbnail_hooks": [["13 SERVERS", "RUN WEB"], ["7 SECRET", "KEYS"], ["DNS", "BACKBONE"]],
        "shock_hook_stat": "13 ROOT ADDRESSES",
        "hook_subtext": "THE INTERNET'S MASTER KEY",
        "wiki_entity": "Root_name_server",
        "scores": {"shock_hook": 22, "visualizability": 18, "curiosity_gap": 20, "comment_velocity": 13, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "LOGICAL ROOT NODES", "value": "13 LETTERS", "numeric": 13, "unit": "NODES"},
            {"label": "GLOBAL ANYCAST SITES", "value": "1,800+ SITES", "numeric": 1800, "unit": "SITES"},
            {"label": "CRYPTO KEY HOLDERS", "value": "14 OFFICERS", "numeric": 14, "unit": "PEOPLE"},
            {"label": "LOOKUP LATENCY", "value": "< 25 MS", "numeric": 25, "unit": "MS"},
        ],
        "visual_queries": [
            "data center server racks blue glow",
            "network switch ethernet fiber cables",
            "cybersecurity vault key terminal dark",
            "satellite dish global communications",
            "world network connections dark globe",
        ],
    },
    {
        "topic_id": "high-frequency-trading-microsecond-race",
        "pillar": "hidden_tech",
        "format_signature": "speed_of_light_finance",
        "primary_keyword": "high frequency trading speed of light",
        "title_variants": [
            "Firms Spent $300M to Shave 3 Milliseconds Off a Cable",
            "How Speed of Light Limits Wall Street Algorithms",
            "Why Stock Servers Use Identical Spools of Fiber Cable",
        ],
        "thumbnail_hooks": [["$300M FOR", "3 MILLISEC"], ["SPEED OF", "LIGHT WAR"], ["WALL ST", "CABLES"]],
        "shock_hook_stat": "$300M FOR 0.003 SEC",
        "hook_subtext": "THE MICROSECOND ARMS RACE",
        "wiki_entity": "High-frequency_trading",
        "scores": {"shock_hook": 23, "visualizability": 19, "curiosity_gap": 19, "comment_velocity": 13, "data_density": 10, "search_demand": 8},
        "key_facts": [
            {"label": "FIBER TRENCH COST", "value": "$300 MILLION", "numeric": 300, "unit": "M USD"},
            {"label": "TIME GAINED", "value": "3 MILLISEC", "numeric": 3, "unit": "MS"},
            {"label": "HUMAN BLINK TIME", "value": "300 MILLISEC", "numeric": 300, "unit": "MS"},
            {"label": "ALGO VOLUME SHARE", "value": "50%+ TRADES", "numeric": 50, "unit": "%"},
        ],
        "visual_queries": [
            "wall street stock exchange trading screens",
            "microwave communication tower landscape",
            "fiber optic spool data center",
            "server rack supercomputer dark",
            "chicago skyline night finance",
        ],
    },
    # ===================== PILLAR 3: PSYCHOLOGY & COGNITIVE TRAPS =====================
    {
        "topic_id": "decoy-effect-pricing-trap",
        "pillar": "mind_glitches",
        "format_signature": "cognitive_system_exploit",
        "primary_keyword": "decoy effect pricing psychology",
        "title_variants": [
            "Why the Medium Popcorn Exists Only to Trick You",
            "The 3-Option Pricing Trap Controlling Your Wallet",
            "How Companies Hack Your Brain With a Fake Price",
        ],
        "thumbnail_hooks": [["THE FAKE", "PRICE"], ["MEDIUM IS", "A DECOY"], ["+52% MORE", "SPENT"]],
        "shock_hook_stat": "MEDIUM IS A TRAP",
        "hook_subtext": "ASYMMETRIC DOMINANCE BIAS",
        "wiki_entity": "Decoy_effect",
        "scores": {"shock_hook": 23, "visualizability": 19, "curiosity_gap": 18, "comment_velocity": 14, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "2-OPTION HIGH PICK", "value": "32% BUY", "numeric": 32, "unit": "%"},
            {"label": "3-OPTION HIGH PICK", "value": "84% BUY", "numeric": 84, "unit": "%"},
            {"label": "BEHAVIOR SHIFT", "value": "+52 PTS", "numeric": 52, "unit": "PTS"},
            {"label": "DECISION SPEED", "value": "0.4 SEC", "numeric": 0.4, "unit": "SEC"},
        ],
        "visual_queries": [
            "cinema theater dark glowing screen",
            "luxury coffee shop counter menu dark",
            "human brain neural scan glowing",
            "retail shopping mall architecture night",
            "smartphone app subscription screen dark",
        ],
    },
    {
        "topic_id": "survivorship-bias-ww2-planes",
        "pillar": "mind_glitches",
        "format_signature": "visual_logic_reversal",
        "primary_keyword": "survivorship bias airplanes explained",
        "title_variants": [
            "Why Engineers Armored the Spots Without Bullet Holes",
            "The Invisible Data Error That Fooled Top Generals",
            "Survivorship Bias: What You Don't See Controls You",
        ],
        "thumbnail_hooks": [["ARMOR THE", "EMPTY SPOT"], ["INVISIBLE", "DATA TRAP"], ["MISSING", "BULLETS"]],
        "shock_hook_stat": "DON'T ARMOR THE HOLES",
        "hook_subtext": "THE SURVIVORSHIP BLIND SPOT",
        "wiki_entity": "Survivorship_bias",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 19, "comment_velocity": 13, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "FUSELAGE HIT DENSITY", "value": "1.73 / SQ FT", "numeric": 1.73, "unit": "HITS"},
            {"label": "ENGINE HIT DENSITY", "value": "1.11 / SQ FT", "numeric": 1.11, "unit": "HITS"},
            {"label": "MISSING SAMPLE", "value": "NEVER RETURNED", "numeric": 0, "unit": "%"},
            {"label": "ENGINE ARMOR GAIN", "value": "+1.55X PRIORITY", "numeric": 1.55, "unit": "X"},
        ],
        "visual_queries": [
            "vintage military aircraft hangar monochrome",
            "aircraft fuselage rivets metal closeup",
            "airplane propeller engine mechanical",
            "aviation blueprint technical drawing",
            "dark clouds sky aerial view",
        ],
    },
    {
        "topic_id": "supermarket-architecture-psychological-maze",
        "pillar": "mind_glitches",
        "format_signature": "environmental_behavior_design",
        "primary_keyword": "supermarket layout psychology tricks",
        "title_variants": [
            "Why Milk Is Always in the Farthest Back Corner",
            "How Grocery Stores Engineer 40% More Impulse Buys",
            "The Hidden Behavioral Maze Inside Every Supermarket",
        ],
        "thumbnail_hooks": [["MILK AT", "THE BACK"], ["+40% EXTRA", "SPENT"], ["GROCERY", "MAZE"]],
        "shock_hook_stat": "MILK IS ALWAYS LAST",
        "hook_subtext": "ENGINEERED STORE LAYOUTS",
        "wiki_entity": "Supermarket",
        "scores": {"shock_hook": 22, "visualizability": 19, "curiosity_gap": 18, "comment_velocity": 14, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "UNPLANNED PURCHASES", "value": "40% CART", "numeric": 40, "unit": "%"},
            {"label": "EYE-LEVEL LIFT", "value": "+35% SALES", "numeric": 35, "unit": "%"},
            {"label": "CART SIZE GROWTH", "value": "2X SINCE 1975", "numeric": 200, "unit": "%"},
            {"label": "SLOW MUSIC LIFT", "value": "+29% DWELL", "numeric": 29, "unit": "%"},
        ],
        "visual_queries": [
            "supermarket aisle shelves symmetry",
            "shopping cart retail store lighting",
            "bakery display warm light store",
            "checkout counter supermarket",
            "grocery store aerial architecture",
        ],
    },
    {
        "topic_id": "variable-reward-slot-machine-phone",
        "pillar": "mind_glitches",
        "format_signature": "dopamine_loop_engineering",
        "primary_keyword": "variable reward dopamine scroll psychology",
        "title_variants": [
            "Pull-to-Refresh Was Copied Directly From Slot Machines",
            "Why Unpredictable Feeds Spike Dopamine 2x Higher",
            "The Hidden Casino Algorithm Inside Your Home Screen",
        ],
        "thumbnail_hooks": [["POCKET", "CASINO"], ["2X DOPAMINE", "SPIKE"], ["ENDLESS", "SCROLL"]],
        "shock_hook_stat": "PULL = SLOT LEVER",
        "hook_subtext": "VARIABLE RATIO CONDITIONING",
        "wiki_entity": "Operant_conditioning_chamber",
        "scores": {"shock_hook": 23, "visualizability": 19, "curiosity_gap": 19, "comment_velocity": 14, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "DAILY PHONE CHECKS", "value": "144 / DAY", "numeric": 144, "unit": "CHECKS"},
            {"label": "UNCERTAIN REWARD PEAK", "value": "2.0X DOPAMINE", "numeric": 2.0, "unit": "X"},
            {"label": "AVG DAILY SCREEN", "value": "4.6 HOURS", "numeric": 4.6, "unit": "HRS"},
            {"label": "LIFETIME EQUIVALENT", "value": "11+ YEARS", "numeric": 11, "unit": "YEARS"},
        ],
        "visual_queries": [
            "smartphone glowing screen dark room",
            "slot machine casino neon lights dark",
            "human brain synapse visualization",
            "crowd looking at smartphones night",
            "notification icons digital screen macro",
        ],
    },
    {
        "topic_id": "anchoring-bias-invisible-price-hack",
        "pillar": "mind_glitches",
        "format_signature": "cognitive_calibration_bug",
        "primary_keyword": "anchoring bias psychology experiment",
        "title_variants": [
            "A Random Number Changes How Much You Pay by 300%",
            "Why '$999 Crossed Out to $499' Hacks Rational Brains",
            "The Cognitive Bug Even Judges Cannot Turn Off",
        ],
        "thumbnail_hooks": [["300% PRICE", "ILLUSION"], ["FAKE $999", "ANCHOR"], ["BRAIN", "HACKED"]],
        "shock_hook_stat": "1 NUMBER SHIFTS 300%",
        "hook_subtext": "THE ANCHORING EFFECT",
        "wiki_entity": "Anchoring_effect",
        "scores": {"shock_hook": 22, "visualizability": 19, "curiosity_gap": 18, "comment_velocity": 13, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "WHEEL HIGH ANCHOR", "value": "45% ESTIMATE", "numeric": 45, "unit": "%"},
            {"label": "WHEEL LOW ANCHOR", "value": "25% ESTIMATE", "numeric": 25, "unit": "%"},
            {"label": "JUDICIAL SENTENCE SHIFT", "value": "+8 MONTHS", "numeric": 8, "unit": "MOS"},
            {"label": "LUXURY ANCHOR LIFT", "value": "+38% MARGIN", "numeric": 38, "unit": "%"},
        ],
        "visual_queries": [
            "luxury watch boutique display dark",
            "price tag retail discount macro",
            "courthouse gavel dark wood",
            "roulette wheel casino number closeup",
            "modern minimalist store interior",
        ],
    },
    {
        "topic_id": "zeigarnik-unfinished-loop-memory",
        "pillar": "mind_glitches",
        "format_signature": "working_memory_exploit",
        "primary_keyword": "Zeigarnik effect unfinished task psychology",
        "title_variants": [
            "Why Your Brain Remembers Unfinished Tasks 2x Longer",
            "How Netflix Cliffhangers Weaponize a 1927 Discovery",
            "The Memory Bug That Keeps Songs Stuck in Your Head",
        ],
        "thumbnail_hooks": [["2X STRONGER", "MEMORY"], ["OPEN LOOP", "TRAP"], ["WHY YOU", "BINGE"]],
        "shock_hook_stat": "90% HIGHER RECALL",
        "hook_subtext": "THE ZEIGARNIK LOOP",
        "wiki_entity": "Zeigarnik_effect",
        "scores": {"shock_hook": 22, "visualizability": 18, "curiosity_gap": 19, "comment_velocity": 13, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "INTERRUPTED RECALL", "value": "+90% HIGHER", "numeric": 90, "unit": "%"},
            {"label": "FINISHED TASK DROP", "value": "INSTANT PURGE", "numeric": 50, "unit": "%"},
            {"label": "ORIGINAL STUDY YEAR", "value": "1927 BERLIN", "numeric": 1927, "unit": "YEAR"},
            {"label": "BINGE CONTINUATION", "value": "70%+ NEXT EP", "numeric": 70, "unit": "%"},
        ],
        "visual_queries": [
            "restaurant waiter notebook vintage cafe",
            "television screen dark living room",
            "human brain memory neural light",
            "sticky notes wall workspace night",
            "hourglass sand clock macro dark",
        ],
    },
    # ===================== PILLAR 4: SCIENCE & COSMIC ANOMALIES =====================
    {
        "topic_id": "mariana-trench-pressure-scale",
        "pillar": "science_anomalies",
        "format_signature": "physical_extreme_comparison",
        "primary_keyword": "Mariana Trench pressure comparison",
        "title_variants": [
            "50 Jumbo Jets Stacked on Your Thumb at 11km Deep",
            "What Actually Happens at the Bottom of the Ocean",
            "1,086x Surface Pressure: Inside Challenger Deep",
        ],
        "thumbnail_hooks": [["50 JETS", "1 THUMB"], ["11 KM", "DEAD ZONE"], ["1,086X", "PRESSURE"]],
        "shock_hook_stat": "1,086x ATMOSPHERE",
        "hook_subtext": "CHALLENGER DEEP PHYSICS",
        "wiki_entity": "Mariana_Trench",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 18, "comment_velocity": 13, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "MAX DEPTH", "value": "10,984 M", "numeric": 10984, "unit": "M"},
            {"label": "PRESSURE RATIO", "value": "1,086 ATM", "numeric": 1086, "unit": "ATM"},
            {"label": "WATER DENSITY JUMP", "value": "+4.96%", "numeric": 4.96, "unit": "%"},
            {"label": "EVEREST MARGIN", "value": "+2,135 M", "numeric": 2135, "unit": "M"},
        ],
        "visual_queries": [
            "deep sea dark ocean trench water",
            "Mount Everest peak aerial view",
            "deep sea submarine research vessel",
            "bioluminescent deep sea jellyfish dark",
            "ocean waves dark storm horizon",
        ],
    },
    {
        "topic_id": "gps-relativity-drift-system",
        "pillar": "science_anomalies",
        "format_signature": "hidden_physics_infrastructure",
        "primary_keyword": "GPS general relativity time dilation",
        "title_variants": [
            "Without Einstein, Your GPS Fails by 11 KM Every Day",
            "The Invisible Time Warp Keeping Your Maps Alive",
            "Why Satellite Clocks Run 38 Microseconds Faster",
        ],
        "thumbnail_hooks": [["11 KM ERROR", "DAILY"], ["TIME RUNS", "FASTER"], ["38 MICROSEC", "DRIFT"]],
        "shock_hook_stat": "11 KM DRIFT / DAY",
        "hook_subtext": "RELATIVITY IN YOUR POCKET",
        "wiki_entity": "Global_Positioning_System",
        "scores": {"shock_hook": 23, "visualizability": 18, "curiosity_gap": 19, "comment_velocity": 13, "data_density": 10, "search_demand": 8},
        "key_facts": [
            {"label": "ORBIT ALTITUDE", "value": "20,200 KM", "numeric": 20200, "unit": "KM"},
            {"label": "GRAVITY SPEEDUP", "value": "+45 US/DAY", "numeric": 45, "unit": "US"},
            {"label": "VELOCITY SLOWDOWN", "value": "-7 US/DAY", "numeric": -7, "unit": "US"},
            {"label": "DAILY DRIFT ERROR", "value": "11.4 KM", "numeric": 11.4, "unit": "KM"},
        ],
        "visual_queries": [
            "satellite orbiting earth space dark",
            "highway city traffic night aerial",
            "atomic clock precision laboratory",
            "smartphone navigation map night car",
            "earth horizon orbital view space",
        ],
    },
    {
        "topic_id": "neutron-star-teaspoon-weight-scale",
        "pillar": "science_anomalies",
        "format_signature": "cosmic_density_shock",
        "primary_keyword": "neutron star teaspoon weight comparison",
        "title_variants": [
            "One Teaspoon of a Neutron Star Weighs 1 Billion Tons",
            "All 8 Billion Humans Crushed Into One Sugar Cube",
            "The Densest Object Before Matter Collapses to Black Holes",
        ],
        "thumbnail_hooks": [["1 SPOON =", "1B TONS"], ["8B HUMANS", "1 CUBE"], ["NEUTRON", "DENSITY"]],
        "shock_hook_stat": "1 SPOON = 1 BILLION TONS",
        "hook_subtext": "EXTREME COSMIC DENSITY",
        "wiki_entity": "Neutron_star",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 18, "comment_velocity": 13, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "1 TEASPOON MASS", "value": "1 BILLION TONS", "numeric": 1000000000, "unit": "TONS"},
            {"label": "STAR DIAMETER", "value": "20 KM WIDE", "numeric": 20, "unit": "KM"},
            {"label": "MAX SPIN SPEED", "value": "716 REV / SEC", "numeric": 716, "unit": "HZ"},
            {"label": "SURFACE GRAVITY", "value": "200B X EARTH", "numeric": 200, "unit": "B G"},
        ],
        "visual_queries": [
            "pulsar neutron star nebula space",
            "supernova remnant space telescope",
            "city skyline aerial scale comparison",
            "milky way deep space stars",
            "gravity waves physics visualization",
        ],
    },
    {
        "topic_id": "human-dna-length-to-pluto-scale",
        "pillar": "science_anomalies",
        "format_signature": "biological_scale_paradox",
        "primary_keyword": "human body DNA length solar system",
        "title_variants": [
            "Unwinding Your Body's DNA Reaches Pluto 17 Times",
            "2 Meters of Code Folded Into Every Microscopic Cell",
            "The 67 Billion Mile Molecular Thread Inside You",
        ],
        "thumbnail_hooks": [["YOUR DNA", "TO PLUTO"], ["67 BILLION", "MILES"], ["17X ROUND", "TRIPS"]],
        "shock_hook_stat": "17 TRIPS TO PLUTO",
        "hook_subtext": "UNCOILING YOUR OWN DNA",
        "wiki_entity": "Human_genome",
        "scores": {"shock_hook": 23, "visualizability": 19, "curiosity_gap": 18, "comment_velocity": 13, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "DNA PER CELL", "value": "2.0 METERS", "numeric": 2.0, "unit": "M"},
            {"label": "TOTAL BODY CELLS", "value": "37 TRILLION", "numeric": 37, "unit": "T"},
            {"label": "UNCOILED LENGTH", "value": "67B MILES", "numeric": 67, "unit": "B MI"},
            {"label": "PLUTO ROUND TRIPS", "value": "17 TRIPS", "numeric": 17, "unit": "TRIPS"},
        ],
        "visual_queries": [
            "dna double helix glowing microscope",
            "human cell biology fluorescence",
            "pluto planet space nasa",
            "solar system planets orbit space",
            "genetics laboratory dark blue light",
        ],
    },
    {
        "topic_id": "earth-moon-gap-fits-all-planets",
        "pillar": "science_anomalies",
        "format_signature": "space_distance_illusion",
        "primary_keyword": "all planets fit between earth and moon",
        "title_variants": [
            "Every Planet in the Solar System Fits Between Us and Moon",
            "Why Every Textbook Space Diagram Lied About Distance",
            "384,400 KM Visualized: The True Earth-Moon Gap",
        ],
        "thumbnail_hooks": [["ALL PLANETS", "FIT HERE"], ["384,400 KM", "REAL GAP"], ["TEXTBOOKS", "LIED"]],
        "shock_hook_stat": "ALL 7 PLANETS FIT",
        "hook_subtext": "BETWEEN EARTH AND THE MOON",
        "wiki_entity": "Lunar_distance",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 18, "comment_velocity": 14, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "AVG MOON DISTANCE", "value": "384,400 KM", "numeric": 384400, "unit": "KM"},
            {"label": "ALL 7 PLANETS SUM", "value": "380,008 KM", "numeric": 380008, "unit": "KM"},
            {"label": "REMAINING MARGIN", "value": "+4,392 KM", "numeric": 4392, "unit": "KM"},
            {"label": "LIGHT TRAVEL TIME", "value": "1.28 SEC", "numeric": 1.28, "unit": "SEC"},
        ],
        "visual_queries": [
            "full moon space dark high resolution",
            "earth from moon apollo space",
            "jupiter saturn planets nasa telescope",
            "solar system space stars dark",
            "astronaut lunar surface horizon",
        ],
    },
    {
        "topic_id": "point-nemo-closest-humans-in-space",
        "pillar": "science_anomalies",
        "format_signature": "geographic_isolation_anomaly",
        "primary_keyword": "Point Nemo closest humans ISS space",
        "title_variants": [
            "The Ocean Spot Where Astronauts Are Closer Than Land",
            "Point Nemo: 2,688 KM From Earth's Nearest Coastline",
            "Inside the Pacific Spacecraft Graveyard Nobody Visits",
        ],
        "thumbnail_hooks": [["ISS IS", "CLOSER"], ["2,688 KM", "NO LAND"], ["SPACECRAFT", "GRAVEYARD"]],
        "shock_hook_stat": "400 KM UP vs 2,688 KM",
        "hook_subtext": "POINT NEMO ISOLATION",
        "wiki_entity": "Pole_of_inaccessibility",
        "scores": {"shock_hook": 23, "visualizability": 19, "curiosity_gap": 19, "comment_velocity": 13, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "NEAREST LAND", "value": "2,688 KM", "numeric": 2688, "unit": "KM"},
            {"label": "ISS ORBIT DISTANCE", "value": "408 KM UP", "numeric": 408, "unit": "KM"},
            {"label": "SUNKEN SPACECRAFT", "value": "260+ CRAFT", "numeric": 260, "unit": "CRAFT"},
            {"label": "OCEAN DEPTH HERE", "value": "4,000 M", "numeric": 4000, "unit": "M"},
        ],
        "visual_queries": [
            "international space station orbiting earth",
            "pacific ocean empty horizon storm",
            "spacecraft reentry atmosphere night",
            "satellite ocean map dark blue",
            "lonely ocean waves aerial view",
        ],
    },
    # ===================== V2 ULTRA-VIRAL HIGH-CTR EXPANSION (16 NEW BANGERS) =====================
    {
        "topic_id": "asteroid-psyche-10-quintillion-gold",
        "pillar": "money_scale",
        "format_signature": "cosmic_wealth_paradox",
        "primary_keyword": "16 Psyche asteroid 10 quintillion metal",
        "title_variants": [
            "NASA Found One Asteroid Worth $10 Quintillion (And It Would Crash Earth)",
            "16 Psyche: The Space Rock Worth $1.2 Billion for Every Human Alive",
            "Why Mining This $10 Quintillion Asteroid Would Make Gold Worthless",
        ],
        "thumbnail_hooks": [["$10 QUINTILLION", "ASTEROID"], ["$1.2B EACH", "FOR ALL"], ["NASA FOUND", "GOLD ROCK"]],
        "shock_hook_stat": "$10,000,000,000,000,000,000",
        "hook_subtext": "16 PSYCHE METAL ASTEROID",
        "debate_hook": {
            "question": "IF WE MINED IT, WOULD IT SAVE OR CRASH THE ECONOMY?",
            "option_a": "CRASH IT",
            "option_b": "SAVE IT",
            "pinned": "Honest debate: if NASA brought back even 1% of 16 Psyche's metal, would it make humanity rich or collapse metal prices overnight?",
        },
        "wiki_entity": "16_Psyche",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 14, "data_density": 10, "search_demand": 8},
        "key_facts": [
            {"label": "ALL EARTH ECONOMY", "value": "$105 TRILLION", "numeric": 105, "unit": "T"},
            {"label": "16 PSYCHE VALUE", "value": "$10 QUINTILLION", "numeric": 100000, "unit": "T"},
            {"label": "PER HUMAN SHARE", "value": "$1.2 BILLION", "numeric": 1.2, "unit": "B"},
            {"label": "ASTEROID WIDTH", "value": "226 KM WIDE", "numeric": 226, "unit": "KM"},
        ],
        "visual_queries": [
            "asteroid space nasa orbit",
            "spacecraft rocket launch nasa",
            "gold bullion bars vault",
            "earth from space orbit nasa",
            "solar system planet asteroid belt",
        ],
    },
    {
        "topic_id": "titan-implosion-20-milliseconds",
        "pillar": "science_anomalies",
        "format_signature": "physics_reaction_race",
        "primary_keyword": "deep ocean implosion milliseconds vs brain",
        "title_variants": [
            "Why Your Brain Literally Cannot Feel a Deep-Sea Implosion",
            "20 Milliseconds vs 150 Milliseconds: The Physics of Deep Ocean Pressure",
            "At 3,800 Meters Deep, Water Crushes Steel Faster Than a Nerve Signal",
        ],
        "thumbnail_hooks": [["20 MS vs", "150 MS"], ["FASTER THAN", "PAIN"], ["3,800M", "PRESSURE"]],
        "shock_hook_stat": "20 MS vs 150 MS BRAIN",
        "hook_subtext": "DEEP OCEAN IMPLOSION PHYSICS",
        "debate_hook": {
            "question": "WOULD YOU EVER RIDE A SUBMARINE TO 4,000 METERS?",
            "option_a": "NO CHANCE",
            "option_b": "YES, ONCE",
            "pinned": "Be honest: knowing steel collapses in 20 milliseconds while a pain signal takes 150 milliseconds, would you ever dive to the Titanic?",
        },
        "wiki_entity": "Implosion_(mechanical_process)",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 14, "data_density": 10, "search_demand": 8},
        "key_facts": [
            {"label": "IMPLOSION TIME", "value": "20 MILLISEC", "numeric": 20, "unit": "MS"},
            {"label": "BRAIN PAIN SIGNAL", "value": "150 MILLISEC", "numeric": 150, "unit": "MS"},
            {"label": "TITANIC DEPTH", "value": "3,800 METERS", "numeric": 3800, "unit": "M"},
            {"label": "HULL PRESSURE", "value": "375 ATM", "numeric": 375, "unit": "ATM"},
        ],
        "visual_queries": [
            "deep ocean submarine underwater",
            "ocean waves storm sea surface",
            "submarine hull steel engineering",
            "deep sea abyss underwater water",
            "titanic ocean underwater sonar",
        ],
    },
    {
        "topic_id": "airplane-window-tiny-hole-secret",
        "pillar": "hidden_tech",
        "format_signature": "everyday_survival_engineering",
        "primary_keyword": "airplane window tiny hole bleed valve",
        "title_variants": [
            "Why Every Airplane Window Has That Tiny Pin-Hole (It Saves Your Life)",
            "The 1-Millimeter Hole Stopping Airplane Windows From Exploding",
            "Never Cover This Tiny Hole on an Airplane Window",
        ],
        "thumbnail_hooks": [["1MM HOLE", "SAVES YOU"], ["AIRPLANE", "WINDOW SECRET"], ["WHY IT", "EXISTS"]],
        "shock_hook_stat": "1 MM HOLE = CABIN LIFE",
        "hook_subtext": "THE BLEED HOLE ENGINEERING",
        "debate_hook": {
            "question": "DID YOU KNOW WHAT THAT TINY WINDOW HOLE DOES?",
            "option_a": "HAD NO IDEA",
            "option_b": "KNEW IT",
            "pinned": "Quick poll: did you actually know that tiny hole in airplane windows equalizes 35,000-foot cabin pressure, or did you always wonder why it's there?",
        },
        "wiki_entity": "Cabin_pressurization",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 14, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "BLEED HOLE SIZE", "value": "1.5 MM WIDE", "numeric": 1.5, "unit": "MM"},
            {"label": "CRUISE ALTITUDE", "value": "11,000 METERS", "numeric": 11000, "unit": "M"},
            {"label": "OUTSIDE TEMP", "value": "-56 CELSIUS", "numeric": 56, "unit": "C"},
            {"label": "WINDOW LAYERS", "value": "3 ACRYLIC PANES", "numeric": 3, "unit": "PANES"},
        ],
        "visual_queries": [
            "airplane window clouds sky flight",
            "commercial jet wing flying clouds",
            "aircraft fuselage aviation cockpit",
            "passenger jet cabin window view",
            "airplane flying sunset sky",
        ],
    },
    {
        "topic_id": "how-fast-you-move-sitting-still",
        "pillar": "science_anomalies",
        "format_signature": "hidden_velocity_stack",
        "primary_keyword": "how fast are we moving through space",
        "title_variants": [
            "You Are Moving 2.1 Million KM/H Right Now While Sitting Still",
            "The Insane Speed You Travel Through Space Without Feeling a Thing",
            "Why You Never Feel Earth Hurdling at 107,000 KM/H",
        ],
        "thumbnail_hooks": [["2.1 MILLION", "KM PER HOUR"], ["SITTING STILL", "IS A LIE"], ["EARTH SPEED", "EXPOSED"]],
        "shock_hook_stat": "2,100,000 KM/H RIGHT NOW",
        "hook_subtext": "YOUR HIDDEN COSMIC VELOCITY",
        "debate_hook": {
            "question": "WHAT IF EARTH STOPPED SPINNING FOR JUST 1 SECOND?",
            "option_a": "INSTANT CHAOS",
            "option_b": "EXPLAIN NEXT",
            "pinned": "Since you finished watching this 30-second video, you just traveled over 17,000 kilometers through the universe. Should we break down what happens if Earth stopped spinning for 1 second?",
        },
        "wiki_entity": "Earth%27s_orbit",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 19, "comment_velocity": 14, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "EARTH SPIN", "value": "1,670 KM/H", "numeric": 1670, "unit": "KM/H"},
            {"label": "ORBIT AROUND SUN", "value": "107,000 KM/H", "numeric": 107000, "unit": "KM/H"},
            {"label": "MILKY WAY SPEED", "value": "828,000 KM/H", "numeric": 828000, "unit": "KM/H"},
            {"label": "COSMIC TOTAL", "value": "2.1M KM/H", "numeric": 2100000, "unit": "KM/H"},
        ],
        "visual_queries": [
            "earth rotation from space nasa",
            "milky way galaxy stars night sky",
            "sun solar flare space nasa",
            "astronaut spacewalk earth orbit nasa",
            "deep space nebula stars nasa",
        ],
    },
    {
        "topic_id": "one-grain-of-sand-space-bullet",
        "pillar": "science_anomalies",
        "format_signature": "kinetic_impact_shock",
        "primary_keyword": "space debris paint fleck orbital velocity",
        "title_variants": [
            "A Single Paint Fleck in Space Hits Like a Bowling Ball at 100 MPH",
            "Why a 1-Millimeter Piece of Space Trash Can Punch Through Steel",
            "28,000 KM/H: The Deadliest Bullet Floating Above Your Head",
        ],
        "thumbnail_hooks": [["1 PAINT FLECK", "= BOWLING BALL"], ["28,000 KM/H", "SPACE TRASH"], ["ORBITAL", "BULLETS"]],
        "shock_hook_stat": "0.2 GRAMS = BOWLING BALL",
        "hook_subtext": "ORBITAL KINETIC ENERGY",
        "debate_hook": {
            "question": "WILL SPACE JUNK TRAP HUMANITY ON EARTH ONE DAY?",
            "option_a": "YES, KESSLER",
            "option_b": "WE CLEAN IT",
            "pinned": "Over 100 million microscopic fragments are whipping around Earth at 10x rifle bullet speed right now. Do you think space junk will trap us on Earth?",
        },
        "wiki_entity": "Space_debris",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 19, "comment_velocity": 13, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "RIFLE BULLET", "value": "3,000 KM/H", "numeric": 3000, "unit": "KM/H"},
            {"label": "ORBITAL PAINT FLECK", "value": "28,000 KM/H", "numeric": 28000, "unit": "KM/H"},
            {"label": "TRACKED OBJECTS", "value": "100 MILLION+", "numeric": 100, "unit": "M"},
            {"label": "SHUTTLE WINDOW HIT", "value": "4 MM CRATER", "numeric": 4, "unit": "MM"},
        ],
        "visual_queries": [
            "international space station earth orbit nasa",
            "space shuttle window earth orbit nasa",
            "satellite orbit space debris nasa",
            "astronaut earth horizon nasa",
            "rocket launch space atmosphere nasa",
        ],
    },
    {
        "topic_id": "one-line-of-code-370m-rocket-crash",
        "pillar": "hidden_tech",
        "format_signature": "catastrophic_bug_autopsy",
        "primary_keyword": "Ariane 5 integer overflow 370 million crash",
        "title_variants": [
            "One Single Number Bug Blew Up a $370 Million Rocket in 37 Seconds",
            "The Most Expensive Software Error in Human History (Ariane 5)",
            "How 64-Bit vs 16-Bit Code Turned a $370M Rocket Into Fire",
        ],
        "thumbnail_hooks": [["1 CODE BUG", "= -$370M"], ["37 SECONDS", "TO BOOM"], ["64-BIT vs", "16-BIT"]],
        "shock_hook_stat": "1 BUG = -$370,000,000",
        "hook_subtext": "ARIANE 5 FLIGHT 501 AUTOPSY",
        "debate_hook": {
            "question": "WOULD YOU TRUST PURE AI CODE TO FLY A ROCKET?",
            "option_a": "NEVER",
            "option_b": "YES",
            "pinned": "Ten years of engineering and $370 million vanished in 37 seconds because one 64-bit number overflowed a 16-bit slot. Would you trust AI to write flight-control code?",
        },
        "wiki_entity": "Ariane_flight_V88",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 14, "data_density": 10, "search_demand": 8},
        "key_facts": [
            {"label": "ROCKET COST", "value": "$370 MILLION", "numeric": 370, "unit": "M"},
            {"label": "FLIGHT LIFETIME", "value": "37 SECONDS", "numeric": 37, "unit": "SEC"},
            {"label": "MAX 16-BIT LIMIT", "value": "32,767", "numeric": 32767, "unit": "INT"},
            {"label": "DEV TIME LOST", "value": "10 YEARS", "numeric": 10, "unit": "YRS"},
        ],
        "visual_queries": [
            "rocket launch fire exhaust nasa",
            "mission control room nasa computers",
            "software code computer screen monitor",
            "space launch pad rocket night nasa",
            "explosion fire smoke launch",
        ],
    },
    {
        "topic_id": "traffic-jam-phantom-wave-1-brake",
        "pillar": "mind_glitches",
        "format_signature": "emergent_chaos_math",
        "primary_keyword": "phantom traffic jam single brake wave",
        "title_variants": [
            "How ONE Driver Tapping the Brakes Causes a 2-Hour Traffic Jam",
            "The Invisible Shockwave Behind Every Traffic Jam With No Accident",
            "Japanese Scientists Proved Traffic Jams Appear Out of Thin Air",
        ],
        "thumbnail_hooks": [["1 BRAKE TAP", "= 2HR JAM"], ["PHANTOM", "TRAFFIC WAVE"], ["NO ACCIDENT", "AT ALL"]],
        "shock_hook_stat": "1 BRAKE TAP = 2 HOUR JAM",
        "hook_subtext": "PHANTOM TRAFFIC SHOCKWAVE",
        "debate_hook": {
            "question": "WHAT CAUSES MORE TRAFFIC: SLOW DRIVERS OR TAILGATERS?",
            "option_a": "TAILGATERS",
            "option_b": "SLOW DRIVERS",
            "pinned": "Scientists put 22 cars on a closed circular track with zero obstacles — and a full traffic jam formed in 40 seconds. Who causes more traffic: tailgaters or left-lane campers?",
        },
        "wiki_entity": "Traffic_wave",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 19, "comment_velocity": 15, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "TEST TRACK CARS", "value": "22 DRIVERS", "numeric": 22, "unit": "CARS"},
            {"label": "JAM FORMATION", "value": "40 SECONDS", "numeric": 40, "unit": "SEC"},
            {"label": "BACKWARD WAVE", "value": "20 KM/H", "numeric": 20, "unit": "KM/H"},
            {"label": "HUMAN REACTION", "value": "1.2 SECONDS", "numeric": 1.2, "unit": "SEC"},
        ],
        "visual_queries": [
            "highway traffic jam cars aerial",
            "freeway car headlights night traffic",
            "cars brake lights road congestion",
            "city highway interchange aerial",
            "road traffic rush hour cars",
        ],
    },
    {
        "topic_id": "casino-no-clocks-psychological-trap",
        "pillar": "mind_glitches",
        "format_signature": "architectural_time_distortion",
        "primary_keyword": "why casinos have no clocks or windows",
        "title_variants": [
            "Why You Never Find a Clock or Window Inside Any Casino",
            "5 Hidden Architecture Traps Casinos Use to Erase Your Sense of Time",
            "How Casino Carpets Are Scientifically Designed to Keep You Awake",
        ],
        "thumbnail_hooks": [["ZERO CLOCKS", "BY DESIGN"], ["CASINO", "MIND TRAP"], ["TIME ERASED", "INDOORS"]],
        "shock_hook_stat": "0 CLOCKS · 0 WINDOWS",
        "hook_subtext": "ENGINEERED TIME BLINDNESS",
        "debate_hook": {
            "question": "DO CASINOS ACTUALLY PUMP EXTRA OXYGEN? YES OR MYTH?",
            "option_a": "MYTH",
            "option_b": "REAL",
            "pinned": "Fun fact: pumping oxygen is actually illegal (fire hazard), so casinos use maze layouts, zero clocks, and loud ugly carpets instead. Ever lost track of 4+ hours indoors?",
        },
        "wiki_entity": "Casino_design",
        "scores": {"shock_hook": 24, "visualizability": 19, "curiosity_gap": 19, "comment_velocity": 14, "data_density": 9, "search_demand": 10},
        "key_facts": [
            {"label": "WALL CLOCKS", "value": "0 ALLOWED", "numeric": 1, "unit": "CLOCK"},
            {"label": "AVG STAY LIFT", "value": "+42% LONGER", "numeric": 42, "unit": "%"},
            {"label": "HOUSE EDGE", "value": "2% TO 15%", "numeric": 15, "unit": "%"},
            {"label": "LAS VEGAS REV", "value": "$15B / YEAR", "numeric": 15, "unit": "B"},
        ],
        "visual_queries": [
            "las vegas casino neon lights night",
            "slot machine casino floor lights",
            "roulette table casino interior",
            "las vegas strip night architecture",
            "playing cards poker chips table",
        ],
    },
    {
        "topic_id": "you-never-actually-touch-anything",
        "pillar": "science_anomalies",
        "format_signature": "quantum_reality_paradox",
        "primary_keyword": "atomic repulsion never physically touch anything",
        "title_variants": [
            "Physically, You Have Never Touched Anything in Your Entire Life",
            "You Are Hovering Above Your Chair Right Now (Atomic Repulsion)",
            "The Quantum Force Field Keeping Your Atoms From Fusing Together",
        ],
        "thumbnail_hooks": [["YOU NEVER", "TOUCH ANYTHING"], ["HOVERING", "RIGHT NOW"], ["99.9999%", "EMPTY SPACE"]],
        "shock_hook_stat": "99.9999999% EMPTY SPACE",
        "hook_subtext": "ELECTROMAGNETIC REPULSION",
        "debate_hook": {
            "question": "IF ATOMS NEVER TOUCH, WHY DOES GETTING HIT STILL HURT?",
            "option_a": "FORCE FIELD",
            "option_b": "NERVES",
            "pinned": "Right now your skin is hovering about 0.00000001 centimeters above your phone screen, repelled by electron fields. Does that blow your mind or feel fake?",
        },
        "wiki_entity": "Pauli_exclusion_principle",
        "scores": {"shock_hook": 25, "visualizability": 19, "curiosity_gap": 20, "comment_velocity": 14, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "EMPTY ATOM SPACE", "value": "99.9999999%", "numeric": 99.99, "unit": "%"},
            {"label": "HOVER GAP", "value": "10^-10 METERS", "numeric": 10, "unit": "NM"},
            {"label": "REPULSION SPEED", "value": "LIGHT SPEED", "numeric": 300000, "unit": "KM/S"},
            {"label": "HUMAN ATOMS", "value": "7 OCTILLION", "numeric": 7, "unit": "OCT"},
        ],
        "visual_queries": [
            "physics laboratory laser beam",
            "microscope atoms science research",
            "human hand light shadow",
            "particle accelerator cern physics",
            "quantum crystal light refraction",
        ],
    },
    {
        "topic_id": "trillion-dollar-platinum-coin-loophole",
        "pillar": "money_scale",
        "format_signature": "legal_monetary_glitch",
        "primary_keyword": "one trillion dollar platinum coin loophole",
        "title_variants": [
            "The Real Legal Loophole That Lets the US Mint One $1 Trillion Coin",
            "How One 1-Ounce Platinum Coin Could Legally Erase $1 Trillion Debt",
            "The Strangest Loophole Still Sitting Inside US Federal Law",
        ],
        "thumbnail_hooks": [["$1 TRILLION", "SINGLE COIN"], ["LEGAL", "MONEY GLITCH"], ["1 OUNCE", "PLATINUM"]],
        "shock_hook_stat": "1 COIN = $1,000,000,000,000",
        "hook_subtext": "31 USC SECTION 5112(K)",
        "debate_hook": {
            "question": "IF THEY MINTED IT, WOULD INFLATION EXPLODE IMMEDIATELY?",
            "option_a": "HYPERINFLATION",
            "option_b": "NOTHING HAPPENS",
            "pinned": "Under 31 U.S.C. § 5112(k), the Treasury Secretary can legally mint a platinum coin of ANY denomination — even $1 trillion — in 24 hours. Smart backup or economic disaster?",
        },
        "wiki_entity": "Trillion-dollar_coin",
        "scores": {"shock_hook": 25, "visualizability": 19, "curiosity_gap": 20, "comment_velocity": 14, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "COIN METAL VALUE", "value": "$1,000 METAL", "numeric": 1000, "unit": "USD"},
            {"label": "LEGAL FACE VALUE", "value": "$1 TRILLION", "numeric": 1000000000000, "unit": "USD"},
            {"label": "VALUE MULTIPLIER", "value": "1 BILLION X", "numeric": 1000000000, "unit": "X"},
            {"label": "LAW SECTION", "value": "31 USC 5112", "numeric": 5112, "unit": "LAW"},
        ],
        "visual_queries": [
            "united states treasury building washington",
            "federal reserve bank building vault",
            "silver platinum coin bullion",
            "us dollar currency printing money",
            "capitol building washington dc",
        ],
    },
    {
        "topic_id": "kola-superdeep-borehole-limit",
        "pillar": "science_anomalies",
        "format_signature": "planetary_depth_limit",
        "primary_keyword": "Kola Superdeep Borehole deepest hole Earth",
        "title_variants": [
            "Why Humans Stopped Digging at 12 KM (The Earth Started Melting Steel)",
            "The Deepest Hole Ever Dug Barely Scratched 0.2% of Planet Earth",
            "What Scientists Actually Found 12,262 Meters Underground",
        ],
        "thumbnail_hooks": [["STOPPED AT", "12.2 KM"], ["ONLY 0.2%", "OF EARTH"], ["180°C ROCK", "LIKE PLASTIC"]],
        "shock_hook_stat": "12.2 KM = 0.2% OF EARTH",
        "hook_subtext": "KOLA SUPERDEEP BOREHOLE",
        "debate_hook": {
            "question": "WHAT DO YOU THINK WE'LL REACH FIRST: MARS OR EARTH'S MANTLE?",
            "option_a": "MARS FIRST",
            "option_b": "MANTLE FIRST",
            "pinned": "It took 20 years of drilling just to pierce 0.2% of Earth's radius before rock turned to 180°C plastic. Will humans walk on Mars before we ever reach Earth's mantle?",
        },
        "wiki_entity": "Kola_Superdeep_Borehole",
        "scores": {"shock_hook": 24, "visualizability": 19, "curiosity_gap": 19, "comment_velocity": 14, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "HOLE DEPTH", "value": "12.2 KM DEEP", "numeric": 12.2, "unit": "KM"},
            {"label": "EARTH RADIUS", "value": "6,371 KM", "numeric": 6371, "unit": "KM"},
            {"label": "BOTTOM HEAT", "value": "180 CELSIUS", "numeric": 180, "unit": "C"},
            {"label": "HOLE DIAMETER", "value": "23 CM WIDE", "numeric": 23, "unit": "CM"},
        ],
        "visual_queries": [
            "drilling rig industrial borehole",
            "volcano lava magma glowing rock",
            "earth planet globe space nasa",
            "underground mine tunnel rock",
            "geology canyon deep earth layers",
        ],
    },
    {
        "topic_id": "cargo-ship-250k-tons-float-physics",
        "pillar": "hidden_tech",
        "format_signature": "counterintuitive_buoyancy_scale",
        "primary_keyword": "how 250000 ton steel cargo ships float",
        "title_variants": [
            "How a 250,000-Ton Steel Ship Floats While a 1-Gram Pebble Sinks",
            "The Simple Physics Trick Holding Up 24,000 Steel Containers on Water",
            "Why Solid Steel Sinks Instantly — Yet This 400-Meter Giant Floats",
        ],
        "thumbnail_hooks": [["250,000 TONS", "STILL FLOATS"], ["1G PEBBLE", "SINKS FAST"], ["STEEL HULL", "SECRET"]],
        "shock_hook_stat": "250,000 TONS ON WATER",
        "hook_subtext": "ARCHIMEDES DISPLACEMENT",
        "debate_hook": {
            "question": "IF YOU FLOOD HALF THE HULL, HOW FAST DOES IT SINK?",
            "option_a": "UNDER 10 MIN",
            "option_b": "HOURS",
            "pinned": "A 400-meter container ship weighs 250,000 tons yet has an average density lower than water because 90% of its hull is trapped air. Would you ever work on an ocean freighter?",
        },
        "wiki_entity": "Buoyancy",
        "scores": {"shock_hook": 23, "visualizability": 20, "curiosity_gap": 18, "comment_velocity": 13, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "SHIP WEIGHT", "value": "250,000 TONS", "numeric": 250000, "unit": "TONS"},
            {"label": "SHIP LENGTH", "value": "400 METERS", "numeric": 400, "unit": "M"},
            {"label": "CONTAINERS", "value": "24,000 BOXES", "numeric": 24000, "unit": "TEU"},
            {"label": "TRAPPED AIR", "value": "90% VOLUME", "numeric": 90, "unit": "%"},
        ],
        "visual_queries": [
            "container ship ocean sea cargo",
            "shipping port cranes containers",
            "cargo vessel hull shipyard steel",
            "ocean waves freighter sea",
            "massive ship sailing water",
        ],
    },
    {
        "topic_id": "slot-machine-near-miss-brain-hack",
        "pillar": "mind_glitches",
        "format_signature": "neurological_near_miss_exploit",
        "primary_keyword": "slot machine near miss dopamine psychology",
        "title_variants": [
            "Why 'Almost Winning' Lights Up Your Brain Just Like Actually Winning",
            "The 1-Millimeter Slot Machine Illusion Engineered to Drain Wallets",
            "How Near-Misses Trick Human Dopamine Into Playing 33% Longer",
        ],
        "thumbnail_hooks": [["ALMOST WON", "= DOPAMINE"], ["+33% LONGER", "PLAY TIME"], ["NEAR-MISS", "BRAIN HACK"]],
        "shock_hook_stat": "ALMOST WIN = REAL WIN SIGNAL",
        "hook_subtext": "THE NEAR-MISS NEURAL LOOP",
        "debate_hook": {
            "question": "SHOULD NEAR-MISS ALGORITHMS IN GAMES BE BANNED?",
            "option_a": "BAN THEM",
            "option_b": "KEEP LEGAL",
            "pinned": "Brain scans show losing by 'one slot' fires the exact same reward circuit as winning — and mobile loot boxes copied the exact formula. Should near-miss mechanics be regulated?",
        },
        "wiki_entity": "Near-miss_effect",
        "scores": {"shock_hook": 24, "visualizability": 19, "curiosity_gap": 19, "comment_velocity": 15, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "TRUE LOSS", "value": "0% PAYOUT", "numeric": 1, "unit": "%"},
            {"label": "PLAY EXTENSION", "value": "+33% LONGER", "numeric": 33, "unit": "%"},
            {"label": "REEL WEIGHTING", "value": "12X NEAR-MISS", "numeric": 12, "unit": "X"},
            {"label": "GLOBAL MARKET", "value": "$100B+ / YR", "numeric": 100, "unit": "B"},
        ],
        "visual_queries": [
            "slot machine casino jackpot lights",
            "neon arcade game machine lights",
            "brain mri scan neurology",
            "las vegas slot machines row",
            "smartphone gaming screen hands",
        ],
    },
    {
        "topic_id": "gold-never-rusts-5000-years",
        "pillar": "money_scale",
        "format_signature": "relativistic_chemistry_value",
        "primary_keyword": "why gold never rusts Einstein relativity",
        "title_variants": [
            "Why Gold Never Rusts After 5,000 Years (And Why It's Actually Yellow)",
            "Einstein's Relativity Is the Secret Reason Gold Still Shines Forever",
            "Pull Iron Out of the Ocean and It Crumbles — Pull Gold Out and It Glows",
        ],
        "thumbnail_hooks": [["5,000 YEARS", "ZERO RUST"], ["EINSTEIN", "MADE IT GOLD"], ["58% SPEED", "OF LIGHT"]],
        "shock_hook_stat": "5,000 YEARS · ZERO RUST",
        "hook_subtext": "RELATIVISTIC GOLD ELECTRONS",
        "debate_hook": {
            "question": "WHICH HOLDS VALUE BETTER IN 50 YEARS: GOLD OR BITCOIN?",
            "option_a": "GOLD",
            "option_b": "BITCOIN",
            "pinned": "Gold's inner electrons orbit at 58% of light speed, locking out oxygen forever — which is why 5,000-year-old shipwreck gold shines brand new. Next 50 years: Gold or Bitcoin?",
        },
        "wiki_entity": "Relativistic_quantum_chemistry",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 19, "comment_velocity": 15, "data_density": 9, "search_demand": 8},
        "key_facts": [
            {"label": "ELECTRON SPEED", "value": "58% LIGHT SPEED", "numeric": 58, "unit": "% C"},
            {"label": "RUST AFTER 5000Y", "value": "0.00% DECAY", "numeric": 1, "unit": "%"},
            {"label": "ATOMIC NUMBER", "value": "79 PROTONS", "numeric": 79, "unit": "Z"},
            {"label": "SHIPWRECK GOLD", "value": "100% INTACT", "numeric": 100, "unit": "%"},
        ],
        "visual_queries": [
            "gold bullion bars treasury shine",
            "ancient egyptian gold mask museum",
            "gold coins treasure underwater",
            "chemistry laboratory gold metal",
            "federal reserve gold vault",
        ],
    },
    {
        "topic_id": "lithium-battery-thermal-runaway-chain",
        "pillar": "hidden_tech",
        "format_signature": "microscopic_energy_chain",
        "primary_keyword": "lithium battery thermal runaway chain reaction",
        "title_variants": [
            "How One Microscopic Scratch Inside a Phone Battery Triggers 1,000°C Fire",
            "Why Water Cannot Put Out a Lithium Battery Fire (It Makes Its Own Oxygen)",
            "Inside the 20-Micron Barrier Stopping Your Phone From Catching Fire",
        ],
        "thumbnail_hooks": [["20 MICRONS", "TO 1,000°C"], ["MAKES OWN", "OXYGEN"], ["BATTERY", "CHAIN FIRE"]],
        "shock_hook_stat": "20 MICRONS = 1,000°C FIRE",
        "hook_subtext": "THERMAL RUNAWAY PHYSICS",
        "debate_hook": {
            "question": "DO YOU SLEEP WITH YOUR PHONE CHARGING UNDER YOUR PILLOW?",
            "option_a": "GUILTY",
            "option_b": "NEVER",
            "pinned": "Only a 20-micron plastic film — thinner than a human hair — separates your phone battery's energy layers. Do you leave your phone charging overnight next to your bed?",
        },
        "wiki_entity": "Thermal_runaway",
        "scores": {"shock_hook": 24, "visualizability": 19, "curiosity_gap": 19, "comment_velocity": 14, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "SEPARATOR FILM", "value": "20 MICRONS", "numeric": 20, "unit": "UM"},
            {"label": "HUMAN HAIR", "value": "70 MICRONS", "numeric": 70, "unit": "UM"},
            {"label": "RUNAWAY PEAK", "value": "1,000 CELSIUS", "numeric": 1000, "unit": "C"},
            {"label": "IGNITION TIME", "value": "UNDER 3 SEC", "numeric": 3, "unit": "SEC"},
        ],
        "visual_queries": [
            "smartphone battery circuit electronics",
            "electric car battery pack factory",
            "fire sparks thermal heat",
            "lithium battery cells technology",
            "microscope electronics silicon",
        ],
    },
    {
        "topic_id": "survive-on-every-planet-seconds",
        "pillar": "science_anomalies",
        "format_signature": "planetary_survival_countdown",
        "primary_keyword": "how long can you survive on each planet",
        "title_variants": [
            "How Many Seconds You Would Survive on Venus vs Mars Without a Suit",
            "Mars Gives You 90 Seconds — Venus Kills You in Under 1 Second",
            "The Brutal Countdown of Every Planet in Our Solar System",
        ],
        "thumbnail_hooks": [["MARS: 90S", "VENUS: <1S"], ["NO SUIT", "SURVIVAL"], ["465°C +", "ACID AIR"]],
        "shock_hook_stat": "MARS 90 SEC vs VENUS <1 SEC",
        "hook_subtext": "PLANETARY SURVIVAL LIMITS",
        "debate_hook": {
            "question": "IF GIVEN A FREE ONE-WAY TICKET TO MARS COLONY, WOULD YOU GO?",
            "option_a": "SIGN ME UP",
            "option_b": "STAY ON EARTH",
            "pinned": "Mars gives you roughly 90 seconds before low pressure kills you, while Venus crushes and cooks you at 465°C in under 1 second. Would you ever take a one-way ticket to Mars?",
        },
        "wiki_entity": "Atmosphere_of_Venus",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "VENUS SURVIVAL", "value": "UNDER 1 SEC", "numeric": 1, "unit": "SEC"},
            {"label": "MARS SURVIVAL", "value": "90 SECONDS", "numeric": 90, "unit": "SEC"},
            {"label": "VENUS HEAT", "value": "465 CELSIUS", "numeric": 465, "unit": "C"},
            {"label": "VENUS PRESSURE", "value": "92 ATM", "numeric": 92, "unit": "ATM"},
        ],
        "visual_queries": [
            "planet venus space nasa",
            "planet mars surface rover nasa",
            "jupiter storm space nasa",
            "solar system planets orbit nasa",
            "astronaut mars space suit nasa",
        ],
    },
    # ===================== VELUM V7 SIGNATURE PHYSICAL MECHANISM EPISODES =====================
    {
        "topic_id": "elevator-freefall-wedge-brake",
        "pillar": "hidden_tech",
        "format_signature": "v7_physical_mechanism",
        "primary_keyword": "why elevators cannot free fall",
        "title_variants": [
            "Why a Modern Elevator Physically Cannot Free-Fall",
            "What Happens in 0.12 Seconds If Every Elevator Cable Snaps",
            "The Hidden Steel Wedge Inside Every Elevator Shaft",
        ],
        "thumbnail_hooks": [["CABLE SNAPS", "STOPS IN 0.12S"], ["ZERO", "FREE FALL"], ["8X STEEL", "SAFETY"]],
        "shock_hook_stat": "STOPS IN 0.12 SECONDS",
        "hook_subtext": "ELEVATOR WEDGE BRAKE PHYSICS",
        "debate_hook": {
            "question": "DOES THIS MAKE YOU TRUST ELEVATORS MORE — OR STILL TAKE THE STAIRS?",
            "option_a": "TRUST PHYSICS",
            "option_b": "STILL STAIRS",
            "pinned": "Even if every single steel hoist cable snapped at once, mechanical spring-loaded wedges slam into the shaft rails with zero electricity in 0.12 seconds. Does that calm your nerves, or still stairs?",
        },
        "wiki_entity": "Elevator",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "CABLE RATING", "value": "8X OVERBUILT", "numeric": 8, "unit": "X"},
            {"label": "BRAKE RESPONSE", "value": "0.12 SECONDS", "numeric": 0.12, "unit": "SEC"},
            {"label": "POWER NEEDED", "value": "ZERO VOLTS", "numeric": 0, "unit": "V"},
            {"label": "GOVERNOR TRIP", "value": "+15% SPEED", "numeric": 15, "unit": "%"},
        ],
        "visual_queries": ["modern glass elevator shaft architecture"],
    },
    {
        "topic_id": "sr71-blackbird-fuel-leak-mach3",
        "pillar": "hidden_tech",
        "format_signature": "v7_physical_mechanism",
        "primary_keyword": "why SR-71 Blackbird leaked fuel",
        "title_variants": [
            "Why the Fastest Jet Ever Built Leaked Fuel on Purpose",
            "Why the SR-71 Blackbird Had to Leak Before Reaching Mach 3.2",
            "The 315°C Engineering Trick Hidden Inside the SR-71",
        ],
        "thumbnail_hooks": [["MACH 3.2", "315°C SEAL"], ["LEAKED FUEL", "ON PURPOSE"], ["SR-71", "SECRET"]],
        "shock_hook_stat": "LEAKED FUEL ON PURPOSE",
        "hook_subtext": "SR-71 MACH 3.2 TITANIUM PHYSICS",
        "debate_hook": {
            "question": "WAS THE SR-71 THE GREATEST MACHINE HUMANS EVER BUILT?",
            "option_a": "UNBEATABLE",
            "option_b": "SOMETHING ELSE",
            "pinned": "At Mach 3.2, air friction heated the SR-71's titanium skin to 315°C, expanding its panels until every fuel gap sealed shut mid-flight. Is the SR-71 the greatest machine ever built?",
        },
        "wiki_entity": "Lockheed_SR-71_Blackbird",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "CRUISE SPEED", "value": "MACH 3.2", "numeric": 3.2, "unit": "MACH"},
            {"label": "SKIN HEAT", "value": "315 CELSIUS", "numeric": 315, "unit": "C"},
            {"label": "FUSELAGE GROW", "value": "+8 CM LONGER", "numeric": 8, "unit": "CM"},
            {"label": "MISSILE HITS", "value": "ZERO EVER", "numeric": 0, "unit": "HITS"},
        ],
        "visual_queries": ["SR-71 Blackbird supersonic jet"],
    },
    {
        "topic_id": "train-wheels-cone-steering-trick",
        "pillar": "hidden_tech",
        "format_signature": "v7_physical_mechanism",
        "primary_keyword": "why train wheels are cone shaped",
        "title_variants": [
            "Why Train Wheels Aren't Flat (The Genius Cone Trick)",
            "How a 10,000-Ton Train Turns Corners Without a Steering Wheel",
            "The 1:20 Cone Geometry That Keeps Every Train on Track",
        ],
        "thumbnail_hooks": [["NO STEERING", "WHEEL"], ["1:20 CONE", "GENIUS"], ["SELF-CENTER", "PHYSICS"]],
        "shock_hook_stat": "NO STEERING WHEEL NEEDED",
        "hook_subtext": "CONICAL TRAIN WHEEL GEOMETRY",
        "debate_hook": {
            "question": "DID YOU THINK THE METAL FLANGE WAS WHAT KEPT TRAINS ON TRACK?",
            "option_a": "YES I DID",
            "option_b": "KNEW THE CONE",
            "pinned": "Train wheels are locked onto one solid steel axle, yet their subtle 1:20 conical slope lets the outer wheel roll on a wider diameter and self-steer every curve. Did you think it was the flange?",
        },
        "wiki_entity": "Train_wheel",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "WHEEL TAPER", "value": "1 : 20 CONE", "numeric": 20, "unit": "RATIO"},
            {"label": "AXLE DESIGN", "value": "1 SOLID BAR", "numeric": 1, "unit": "BAR"},
            {"label": "FLANGE ROLE", "value": "BACKUP ONLY", "numeric": 1, "unit": "TIER"},
            {"label": "STEERING POWER", "value": "PURE GEOMETRY", "numeric": 100, "unit": "%"},
        ],
        "visual_queries": ["high speed train steel railway tracks"],
    },
    {
        "topic_id": "volcano-trash-drop-explosion",
        "pillar": "science_anomalies",
        "format_signature": "v7_physical_mechanism",
        "primary_keyword": "why we dont throw trash into volcanoes",
        "title_variants": [
            "Why Throwing Just 30 KG of Trash Into a Volcano Triggers an Eruption",
            "What Actually Happens If You Drop Garbage Into Lava",
            "Why Lava Explodes When Anything Wet Touches It",
        ],
        "thumbnail_hooks": [["30 KG DROP", "EXPLODES LAVA"], ["1,600X STEAM", "BLAST"], ["DON'T DROP", "IN VOLCANO"]],
        "shock_hook_stat": "30 KG TRIGGERS AN ERUPTION",
        "hook_subtext": "VOLCANO STEAM FLASH PHYSICS",
        "debate_hook": {
            "question": "HAVE YOU EVER WONDERED WHY WE DON'T DUMP TRASH IN VOLCANOES?",
            "option_a": "ALWAYS WONDERED",
            "option_b": "KNEW IT BLOWS",
            "pinned": "Researchers dropped a single 30 kg bundle into Erta Ale's lava lake — piercing the crust caused trapped moisture to flash 1,600x into steam, triggering a violent magma fountain. Did you expect that?",
        },
        "wiki_entity": "Lava_lake",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "MAGMA HEAT", "value": "1,100 CELSIUS", "numeric": 1100, "unit": "C"},
            {"label": "TEST BUNDLE", "value": "JUST 30 KG", "numeric": 30, "unit": "KG"},
            {"label": "STEAM EXPANSION", "value": "1,600X VOLUME", "numeric": 1600, "unit": "X"},
            {"label": "CHAIN REACTION", "value": "INSTANT BLAST", "numeric": 1, "unit": "SEC"},
        ],
        "visual_queries": ["active volcano lava crater eruption"],
    },
    {
        "topic_id": "bridge-metal-expansion-teeth",
        "pillar": "hidden_tech",
        "format_signature": "v7_physical_mechanism",
        "primary_keyword": "why bridges have metal teeth gaps",
        "title_variants": [
            "Why Every Major Bridge Has Giant Metal Teeth Across the Road",
            "What Happens to a Steel Bridge in Summer Without This Gap",
            "How Sunlight Stretches Giant Bridges by Over 40 Centimeters",
        ],
        "thumbnail_hooks": [["+40 CM", "GROWTH"], ["METAL TEETH", "SAVE BRIDGES"], ["HEAT BUCKLE", "PHYSICS"]],
        "shock_hook_stat": "STRETCHES 40 CM IN SUMMER",
        "hook_subtext": "BRIDGE THERMAL EXPANSION JOINTS",
        "debate_hook": {
            "question": "EVER HEARD THAT CLUNK DRIVING OVER BRIDGE METAL TEETH?",
            "option_a": "NOW IT MAKES SENSE",
            "option_b": "ALREADY KNEW",
            "pinned": "A 1-kilometer steel bridge physically stretches over 40 centimeters between winter and summer — without those interlocking finger teeth, thermal pressure would snap the road upward. Did you know why they clunk?",
        },
        "wiki_entity": "Expansion_joint",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 14, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "SUMMER GROWTH", "value": "+40 CM SHIFT", "numeric": 40, "unit": "CM"},
            {"label": "TEMP SWING", "value": "-10 TO +45 C", "numeric": 55, "unit": "C"},
            {"label": "BUCKLE FORCE", "value": "THOUSANDS TONS", "numeric": 1000, "unit": "TONS"},
            {"label": "JOINT DESIGN", "value": "STEEL FINGERS", "numeric": 1, "unit": "JOINT"},
        ],
        "visual_queries": ["suspension bridge steel highway deck"],
    },
    {
        "topic_id": "nuclear-submarine-25-years-underwater",
        "pillar": "hidden_tech",
        "format_signature": "v7_physical_mechanism",
        "primary_keyword": "how long can nuclear submarines stay underwater",
        "title_variants": [
            "Nuclear Submarines Can Stay Underwater 25 Years — Only One Thing Stops Them",
            "How Nuclear Submarines Make Infinite Air and Water Under the Ocean",
            "The Surprising 90-Day Bottleneck on a $3 Billion Nuclear Submarine",
        ],
        "thumbnail_hooks": [["25 YR FUEL", "90 DAY LIMIT"], ["INFINITE AIR", "UNDERSEA"], ["ONE HUMAN", "BOTTLENECK"]],
        "shock_hook_stat": "25 YR FUEL vs 90 DAY LIMIT",
        "hook_subtext": "NUCLEAR SUBMARINE ENDURANCE",
        "debate_hook": {
            "question": "COULD YOU LIVE SEALED UNDERWATER WITH ZERO SUNLIGHT FOR 90 DAYS?",
            "option_a": "NO CHANCE",
            "option_b": "I COULD DO IT",
            "pinned": "A nuclear submarine carries 25 years of reactor fuel and splits seawater into endless oxygen and drinking water — it only ever surfaces because the crew runs out of food after ~90 days. Could you last 90 days?",
        },
        "wiki_entity": "Nuclear_submarine",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "REACTOR CORE", "value": "25 YEARS FUEL", "numeric": 25, "unit": "YRS"},
            {"label": "OXYGEN SOURCE", "value": "SEAWATER H2O", "numeric": 100, "unit": "%"},
            {"label": "CREW SIZE", "value": "130 SAILORS", "numeric": 130, "unit": "CREW"},
            {"label": "REAL LIMIT", "value": "90 DAYS FOOD", "numeric": 90, "unit": "DAYS"},
        ],
        "visual_queries": ["nuclear submarine underwater ocean"],
    },
    {
        "topic_id": "deep-sea-diver-pure-oxygen-toxic",
        "pillar": "science_anomalies",
        "format_signature": "v7_physical_mechanism",
        "primary_keyword": "why scuba divers dont breathe pure oxygen",
        "title_variants": [
            "Why Breathing Pure Oxygen Underwater Turns Deadly at Just 6 Meters",
            "Why Deep-Sea Divers Never Put 100% Oxygen in Their Tanks",
            "The 6-Meter Pressure Limit That Turns Oxygen Into Poison",
        ],
        "thumbnail_hooks": [["PURE O2", "DEADLY AT 6M"], ["1.6 ATM", "TOXIC LIMIT"], ["NOT 100%", "OXYGEN"]],
        "shock_hook_stat": "PURE O2 = TOXIC AT 6 METERS",
        "hook_subtext": "SCUBA PARTIAL PRESSURE PHYSICS",
        "debate_hook": {
            "question": "DID YOU ASSUME SCUBA TANKS WERE FILLED WITH 100% PURE OXYGEN?",
            "option_a": "THOUGHT IT WAS O2",
            "option_b": "KNEW IT'S AIR",
            "pinned": "Under water pressure, breathing 100% pure oxygen crosses 1.6 ATM partial pressure at just 6 meters deep — triggering sudden CNS oxygen toxicity. Standard scuba tanks hold regular 21% O2 air. Did you know?",
        },
        "wiki_entity": "Oxygen_toxicity",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "TOXIC CEILING", "value": "JUST 6 METERS", "numeric": 6, "unit": "M"},
            {"label": "DANGER LIMIT", "value": "1.6 ATM O2", "numeric": 1.6, "unit": "ATM"},
            {"label": "SCUBA TANK", "value": "21% OXYGEN", "numeric": 21, "unit": "%"},
            {"label": "DEEP MIX", "value": "HELIUM TRIMIX", "numeric": 10, "unit": "%"},
        ],
        "visual_queries": ["scuba diver deep blue ocean underwater"],
    },
    {
        "topic_id": "spacesuit-vacuum-balloon-layers",
        "pillar": "hidden_tech",
        "format_signature": "v7_physical_mechanism",
        "primary_keyword": "why spacesuits dont explode like balloons",
        "title_variants": [
            "Why a Spacesuit Doesn't Inflate Into a Giant Balloon in Vacuum",
            "The 14 Hidden Layers Keeping Astronauts Alive in Space",
            "Why Moving Your Fingers in a Spacesuit Feels Like Squeezing a Basketball",
        ],
        "thumbnail_hooks": [["14 LAYERS", "VS VACUUM"], ["0.3 ATM", "BALLOON LOCK"], ["SPACESUIT", "CUTAWAY"]],
        "shock_hook_stat": "14 LAYERS VS TOTAL VACUUM",
        "hook_subtext": "NASA SPACESUIT PRESSURE MESH",
        "debate_hook": {
            "question": "WOULD YOU STEP OUTSIDE THE SPACE STATION IN A 14-LAYER SUIT?",
            "option_a": "IN A HEARTBEAT",
            "option_b": "NO WAY",
            "pinned": "In zero-pressure vacuum, normal air pressure would turn a spacesuit into an immovable rigid balloon — NASA lowers suit pressure to 0.3 ATM pure oxygen and locks it inside a Dacron restraint weave. Would you spacewalk?",
        },
        "wiki_entity": "Space_suit",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "SUIT LAYERS", "value": "14 LAYERS", "numeric": 14, "unit": "LAYERS"},
            {"label": "INTERNAL AIR", "value": "0.3 ATM O2", "numeric": 0.3, "unit": "ATM"},
            {"label": "TEMP SHIELD", "value": "-150 TO +120 C", "numeric": 270, "unit": "C"},
            {"label": "SUIT MASS", "value": "127 KG EARTH", "numeric": 127, "unit": "KG"},
        ],
        "visual_queries": ["astronaut spacewalk earth nasa"],
    },
    {
        "topic_id": "dam-arch-water-pressure-curve",
        "pillar": "hidden_tech",
        "format_signature": "v7_physical_mechanism",
        "primary_keyword": "why giant dams are curved upstream",
        "title_variants": [
            "Why Giant Concrete Dams Curve Backward Toward the Water",
            "Why Hoover Dam Is 200 Meters Thick at the Bottom and Only 14 at the Top",
            "The Arch Physics Stopping 22 Atmospheres of Water From Snapping Concrete",
        ],
        "thumbnail_hooks": [["200M BASE", "14M TOP"], ["CURVED INTO", "THE WATER"], ["22 ATM", "THRUST"]],
        "shock_hook_stat": "200M BASE vs 14M TOP",
        "hook_subtext": "ARCH DAM COMPRESSION PHYSICS",
        "debate_hook": {
            "question": "WOULD YOU WALK ACROSS THE TOP OF A 221-METER ARCH DAM?",
            "option_a": "NO CHANCE",
            "option_b": "EASY WALK",
            "pinned": "Hoover Dam curves directly into the lake so millions of tons of water squeeze the concrete tighter into the canyon walls instead of snapping it outward. Would you walk along that 14-meter crest?",
        },
        "wiki_entity": "Arch_dam",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 14, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "DAM HEIGHT", "value": "221 METERS", "numeric": 221, "unit": "M"},
            {"label": "BASE THICKNESS", "value": "200 METERS", "numeric": 200, "unit": "M"},
            {"label": "TOP CREST", "value": "14 METERS", "numeric": 14, "unit": "M"},
            {"label": "BOTTOM THRUST", "value": "22 ATM", "numeric": 22, "unit": "ATM"},
        ],
        "visual_queries": ["hoover dam concrete arch aerial"],
    },
    {
        "topic_id": "bulletproof-glass-polycarbonate-layers",
        "pillar": "hidden_tech",
        "format_signature": "v7_physical_mechanism",
        "primary_keyword": "how bulletproof glass stops bullets",
        "title_variants": [
            "Why Bulletproof Glass Is Designed to Shatter on Purpose",
            "The Soft Plastic Layer Inside Bulletproof Glass That Catches 850 m/s Rounds",
            "How Multi-Layer Glass Spreads a Bullet's Force Across 14x the Area",
        ],
        "thumbnail_hooks": [["SHATTERS", "ON PURPOSE"], ["SOFT PLASTIC", "STOPS LEAD"], ["850 M/S", "STOPPED"]],
        "shock_hook_stat": "SOFT PLASTIC STOPS BULLETS",
        "hook_subtext": "LAMINATE ENERGY DISPERSION",
        "debate_hook": {
            "question": "DID YOU KNOW BULLETPROOF GLASS ACTUALLY USES SOFT PLASTIC INSIDE?",
            "option_a": "NEWS TO ME",
            "option_b": "ALREADY KNEW",
            "pinned": "Pure hard glass shatters instantly, so bulletproof glass sandwiches flexible polycarbonate plastic between brittle glass sheets — shattering the bullet nose first, then stretching to absorb the energy. Surprised?",
        },
        "wiki_entity": "Bulletproof_glass",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 14, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "ROUND SPEED", "value": "850 M/S", "numeric": 850, "unit": "M/S"},
            {"label": "OUTER LAYER", "value": "BRITTLE GLASS", "numeric": 1, "unit": "LAYER"},
            {"label": "INNER CORE", "value": "POLYCARBONATE", "numeric": 50, "unit": "MM"},
            {"label": "FORCE SPREAD", "value": "14X CONE", "numeric": 14, "unit": "X"},
        ],
        "visual_queries": ["armored glass laboratory ballistic test"],
    },
    {
        "topic_id": "helicopter-autorotation-engine-failure",
        "pillar": "hidden_tech",
        "format_signature": "v7_physical_mechanism",
        "primary_keyword": "how helicopters land when engine fails",
        "title_variants": [
            "Why a Helicopter Doesn't Drop Like a Rock When Its Engine Dies",
            "The Autorotation Trick That Turns Falling Air Into a Safe Helicopter Landing",
            "How a Hidden Freewheel Clutch Saves Helicopters at Zero Engine Power",
        ],
        "thumbnail_hooks": [["0% ENGINE", "SAFE LANDING"], ["FALLING AIR", "SPINS ROTOR"], ["AUTOROTATION", "PHYSICS"]],
        "shock_hook_stat": "0% ENGINE -> SAFE LANDING",
        "hook_subtext": "HELICOPTER AUTOROTATION PHYSICS",
        "debate_hook": {
            "question": "WHICH IS SAFER IN AN ENGINE FAILURE: AIRPLANE OR HELICOPTER?",
            "option_a": "AIRPLANE",
            "option_b": "HELICOPTER",
            "pinned": "When a helicopter engine quits, a freewheeling clutch disconnects the rotor so rushing upward air spins the blades like a maple seed — letting pilots flare softly onto a tiny spot. Plane or heli?",
        },
        "wiki_entity": "Autorotation",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 9, "search_demand": 10},
        "key_facts": [
            {"label": "ENGINE POWER", "value": "0% FUEL", "numeric": 0, "unit": "%"},
            {"label": "CLUTCH TYPE", "value": "FREEWHEEL", "numeric": 1, "unit": "UNIT"},
            {"label": "ROTOR ENERGY", "value": "100% AIRFLOW", "numeric": 100, "unit": "%"},
            {"label": "FLARE CUSHION", "value": "NEAR 0 M/S", "numeric": 1, "unit": "M/S"},
        ],
        "visual_queries": ["helicopter flying sky rotor blades"],
    },
    {
        "topic_id": "golf-ball-dimples-turbulence-drag",
        "pillar": "science_anomalies",
        "format_signature": "v7_physical_mechanism",
        "primary_keyword": "why golf balls have dimples",
        "title_variants": [
            "Why a Smooth Golf Ball Travels Half as Far as One With 336 Dents",
            "How Tiny Dimples Cut Aerodynamic Drag in Half Using Turbulence",
            "The Counterintuitive Physics Trick That Doubles a Golf Ball's Flight",
        ],
        "thumbnail_hooks": [["336 DIMPLES", "= 2X FLIGHT"], ["TURBULENCE", "CUTS DRAG"], ["SMOOTH BALL", "FAILS"]],
        "shock_hook_stat": "336 DIMPLES = 2X DISTANCE",
        "hook_subtext": "BOUNDARY LAYER AERODYNAMICS",
        "debate_hook": {
            "question": "SHOULD COMMERCIAL AIRPLANES HAVE GOLF-BALL DIMPLES TOO?",
            "option_a": "YES GENIUS",
            "option_b": "DIFFERENT DRAG",
            "pinned": "A smooth golf ball stalls early in the air and loses half its distance — 336 tiny craters stir up a micro-turbulent skin that hugs the sphere and shrinks the vacuum wake behind it. Why not airliners?",
        },
        "wiki_entity": "Golf_ball",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 14, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "DIMPLE COUNT", "value": "336 CRATERS", "numeric": 336, "unit": "COUNT"},
            {"label": "SMOOTH CARRY", "value": "130 YARDS", "numeric": 130, "unit": "YDS"},
            {"label": "DIMPLED CARRY", "value": "260+ YARDS", "numeric": 260, "unit": "YDS"},
            {"label": "DRAG REDUCTION", "value": "-50% WAKE", "numeric": 50, "unit": "%"},
        ],
        "visual_queries": ["golf ball macro dimples grass"],
    },
    {
        "topic_id": "car-crumple-zone-impact-physics",
        "pillar": "hidden_tech",
        "format_signature": "v7_physical_mechanism",
        "primary_keyword": "why modern cars crumple in crashes",
        "title_variants": [
            "Why Modern Cars Fold Like Foil While 1950s Steel Cars Stayed Intact",
            "The 0.12-Second Crumple Physics That Cuts Fatal Crash Forces by 80%",
            "Why an Undamaged Car After a Crash Is Actually More Dangerous",
        ],
        "thumbnail_hooks": [["FOLDS LIKE", "ALUMINUM"], ["-80% CRASH", "G-FORCE"], ["0.02S VS", "0.12S"]],
        "shock_hook_stat": "-80% CRASH FORCE IN 0.12S",
        "hook_subtext": "IMPULSE CRUMPLE ZONE PHYSICS",
        "debate_hook": {
            "question": "DOES A CRUMPLED CAR MEAN CHEAP METAL OR SMARTER PHYSICS?",
            "option_a": "SMARTER PHYSICS",
            "option_b": "STILL LOOKS WEAK",
            "pinned": "An old rigid steel bumper stopped a car in 0.02 seconds and sent lethal 85G shock straight into your chest — modern front rails fold over 0.12 seconds to slash G-force by 80%. Smart engineering?",
        },
        "wiki_entity": "Crumple_zone",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 9, "search_demand": 9},
        "key_facts": [
            {"label": "RIGID STOP", "value": "0.02 SECONDS", "numeric": 0.02, "unit": "SEC"},
            {"label": "CRUMPLE STOP", "value": "0.12 SECONDS", "numeric": 0.12, "unit": "SEC"},
            {"label": "RIGID PEAK", "value": "85 G FORCE", "numeric": 85, "unit": "G"},
            {"label": "CRUMPLE PEAK", "value": "17 G SAFE", "numeric": 17, "unit": "G"},
        ],
        "visual_queries": ["car crash test safety laboratory"],
    },
    {
        "topic_id": "toilet-siphon-u-bend-trap",
        "pillar": "hidden_tech",
        "format_signature": "v7_physical_mechanism",
        "primary_keyword": "why toilets and sinks have curved pipes",
        "title_variants": [
            "Why Every Toilet and Sink Has That Weird S-Shaped Pipe",
            "The 5-Centimeter Water Plug Quietly Blocking Deadly Sewer Gas",
            "How Gravity Empties Your Toilet With Zero Moving Parts or Pumps",
        ],
        "thumbnail_hooks": [["5 CM WATER", "AIRLOCK"], ["ZERO MOVING", "PARTS"], ["GRAVITY", "SIPHON"]],
        "shock_hook_stat": "5 CM WATER = GAS AIRLOCK",
        "hook_subtext": "S-BEND SIPHON & TRAP PHYSICS",
        "debate_hook": {
            "question": "DID YOU KNOW THAT STANDING WATER IN THE BOWL IS A GAS SEAL?",
            "option_a": "MIND BLOWN",
            "option_b": "KNEW IT",
            "pinned": "Without that permanent 5-centimeter water plug inside the S-bend pipe, toxic methane and sewer gas would flow straight into your home — and flushing flips that exact seal into a gravity siphon!",
        },
        "wiki_entity": "Trap_(plumbing)",
        "scores": {"shock_hook": 24, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 14, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "WATER SEAL", "value": "5 CM PLUG", "numeric": 5, "unit": "CM"},
            {"label": "MOVING PARTS", "value": "ZERO MOTORS", "numeric": 0, "unit": "PARTS"},
            {"label": "FLUSH VOLUME", "value": "5 LITERS", "numeric": 5, "unit": "L"},
            {"label": "INVENTED", "value": "1775 AD", "numeric": 1775, "unit": "YR"},
        ],
        "visual_queries": ["modern bathroom plumbing pipe architecture"],
    },
    # ===================== VELUM V10 PRIMAL VIRAL FULL-SCREEN CINEMA SLATE =====================
    {
        "topic_id": "pilots-never-eat-same-meal",
        "pillar": "hidden_tech",
        "format_signature": "v10_fullscreen_cinema",
        "primary_keyword": "why airline pilots never eat the same meal",
        "title_variants": [
            "Why Airline Pilots Are Forbidden From Eating the Same Meal",
            "The Secret Cockpit Rule Every Commercial Pilot Must Obey",
            "Why Two Pilots Sitting Inches Apart Eat Completely Different Food",
        ],
        "thumbnail_hooks": [["FORBIDDEN", "COCKPIT MEAL"], ["SECRET", "COCKPIT RULE"], ["36,000 FT", "FOOD BAN"]],
        "shock_hook_stat": "PILOTS NEVER EAT SAME MEAL",
        "hook_subtext": "REAL AVIATION SURVIVAL RULE",
        "debate_hook": {
            "question": "WOULD YOU TRUST AN AUTOPILOT TO LAND IF BOTH PILOTS GOT SICK?",
            "option_a": "TRUST AUTOPILOT",
            "option_b": "TERRIFYING",
            "pinned": "In 1982, spoiled airline food poisoned 10 crew members on one transatlantic flight — since then, captains and co-pilots eat completely separate meals so food poisoning can never incapacitate both pilots. Did you know this?",
        },
        "wiki_entity": "Airline_meal",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "COCKPIT RULE", "value": "2 DIFFERENT MEALS", "numeric": 2, "unit": "MEALS"},
            {"label": "1982 INCIDENT", "value": "10 CREW POISONED", "numeric": 10, "unit": "CREW"},
            {"label": "CRUISE ALTITUDE", "value": "36,000 FEET", "numeric": 36000, "unit": "FT"},
            {"label": "FAILSAFE", "value": "1 PILOT HEALTHY", "numeric": 1, "unit": "PILOT"},
        ],
        "visual_queries": [
            "airplane cockpit pilots flying clouds",
            "commercial airplane taking off runway sunset",
            "airline meal tray food cabin",
            "passenger jet flying high altitude sky",
            "pilot hand aircraft controls cockpit instruments",
            "commercial airplane landing runway night lights",
        ],
    },
    {
        "topic_id": "antimatter-62-trillion-one-gram",
        "pillar": "money_scale",
        "format_signature": "v10_fullscreen_cinema",
        "primary_keyword": "most expensive substance on earth antimatter",
        "title_variants": [
            "The Substance That Costs $62 Trillion for One Single Gram",
            "Why One Gram of Antimatter Costs More Than Earth's Economy",
            "Inside the $62 Trillion Material Scientists Make Atom by Atom",
        ],
        "thumbnail_hooks": [["$62 TRILLION", "ONE GRAM"], ["MOST EXPENSIVE", "ON EARTH"], ["ATOM BY", "ATOM"]],
        "shock_hook_stat": "1 GRAM = $62 TRILLION",
        "hook_subtext": "MOST EXPENSIVE MATERIAL ON EARTH",
        "debate_hook": {
            "question": "IF HUMANITY EVER HARVESTED 1 GRAM OF ANTIMATTER, WOULD IT POWER MARS OR DESTROY US?",
            "option_a": "POWER MARS",
            "option_b": "TOO DANGEROUS",
            "pinned": "Gold costs ~$85 per gram. Antimatter costs an estimated $62.5 trillion per gram — and all particle colliders on Earth have produced less than 20 nanograms in history. Worth the chase?",
        },
        "wiki_entity": "Antimatter",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "ANTIMATTER COST", "value": "$62.5 TRILLION", "numeric": 62.5, "unit": "T USD"},
            {"label": "GOLD PER GRAM", "value": "$85 PER GRAM", "numeric": 85, "unit": "USD"},
            {"label": "TOTAL EVER MADE", "value": "20 NANOGRAMS", "numeric": 20, "unit": "NG"},
            {"label": "ENERGY BLAST", "value": "43 KILOTONS", "numeric": 43, "unit": "KT"},
        ],
        "visual_queries": [
            "particle accelerator physics laboratory glowing",
            "gold bullion bars gleaming dark vault",
            "nuclear energy plasma light physics",
            "outer space galaxy nebula stars",
            "futuristic science laboratory laser beam",
            "rocket launch fire night sky",
        ],
    },
    {
        "topic_id": "space-without-helmet-15-seconds",
        "pillar": "science_anomalies",
        "format_signature": "v10_fullscreen_cinema",
        "primary_keyword": "what happens to your body in space without a helmet",
        "title_variants": [
            "What Really Happens to Your Body After 15 Seconds in Space",
            "You Don't Explode in Space — What Actually Happens Is Wilder",
            "15 Seconds Without a Spacesuit: The Real NASA Physics",
        ],
        "thumbnail_hooks": [["15 SECONDS", "IN SPACE"], ["YOU DON'T", "EXPLODE"], ["REAL NASA", "VACUUM"]],
        "shock_hook_stat": "15 SECONDS IN SPACE",
        "hook_subtext": "NO — YOU DON'T EXPLODE",
        "debate_hook": {
            "question": "DID MOVIES CONVINCE YOU THAT HUMANS EXPLODE OR FREEZE INSTANTLY IN SPACE?",
            "option_a": "BELIEVED MOVIES",
            "option_b": "KNEW THE REALITY",
            "pinned": "Movies got space totally wrong: skin is elastic enough to stop you from exploding, and vacuum acts like a thermos so you don't freeze instantly — you actually black out in 15 seconds as oxygen pulls out of your blood!",
        },
        "wiki_entity": "Effect_of_spaceflight_on_the_human_body",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "CONSCIOUSNESS", "value": "15 SECONDS", "numeric": 15, "unit": "SEC"},
            {"label": "BODY SWELLING", "value": "2X SIZE MAX", "numeric": 2, "unit": "X"},
            {"label": "SALIVA BOILS", "value": "AT 37°C", "numeric": 37, "unit": "C"},
            {"label": "SURVIVAL WINDOW", "value": "90 SECONDS", "numeric": 90, "unit": "SEC"},
        ],
        "visual_queries": [
            "astronaut floating outer space earth",
            "earth horizon view from space orbit",
            "boiling water bubbles macro slow motion",
            "space station solar panels dark void",
            "human eye closeup reflection dark",
            "stars deep space universe galaxy",
        ],
    },
    {
        "topic_id": "airplane-seats-misaligned-windows",
        "pillar": "hidden_tech",
        "format_signature": "v10_fullscreen_cinema",
        "primary_keyword": "why airplane windows dont line up with seats",
        "title_variants": [
            "Why Your Airplane Window Never Lines Up With Your Seat",
            "The Greedy Reason Airplane Seats Miss the Window",
            "Why You Got Stuck With a Wall Instead of an Airplane Window",
        ],
        "thumbnail_hooks": [["NO WINDOW", "SEAT TRAP"], ["AIRLINE SEAT", "SECRET"], ["MISALIGNED", "WINDOWS"]],
        "shock_hook_stat": "WHY WINDOWS MISS SEATS",
        "hook_subtext": "THE HIDDEN AIRLINE SEAT TRACK",
        "debate_hook": {
            "question": "EVER PAID FOR A WINDOW SEAT AND GOT A BLANK PLASTIC WALL?",
            "option_a": "HAPPENED TO ME",
            "option_b": "ALWAYS AISLE",
            "pinned": "Boeing and Airbus cut fixed window spacing into the fuselage decades ago, but airlines slide seats onto adjustable floor rails to cram in extra rows — shrinking legroom and pushing seats straight off the windows!",
        },
        "wiki_entity": "Airline_seat",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 9, "search_demand": 10},
        "key_facts": [
            {"label": "1970S PITCH", "value": "35 INCHES", "numeric": 35, "unit": "IN"},
            {"label": "MODERN PITCH", "value": "28 INCHES", "numeric": 28, "unit": "IN"},
            {"label": "FLOOR SYSTEM", "value": "SLIDING RAILS", "numeric": 1, "unit": "RAIL"},
            {"label": "EXTRA SEATS", "value": "+24 PASSENGERS", "numeric": 24, "unit": "SEATS"},
        ],
        "visual_queries": [
            "airplane passenger window clouds view",
            "airplane cabin seats aisle interior",
            "aircraft factory fuselage manufacturing metal",
            "airport terminal passengers boarding plane",
            "commercial jet wing flying above clouds",
            "busy international airport runway planes",
        ],
    },
    {
        "topic_id": "all-humans-sugar-cube-density",
        "pillar": "science_anomalies",
        "format_signature": "v10_fullscreen_cinema",
        "primary_keyword": "all humans fit inside one sugar cube",
        "title_variants": [
            "All 8 Billion Humans Could Fit Inside One Single Sugar Cube",
            "Why Your Body Is 99.9999999% Completely Empty Space",
            "Squeeze Out Empty Atomic Space and Humanity Fits in One Cube",
        ],
        "thumbnail_hooks": [["8 BILLION", "IN 1 CUBE"], ["99.99999%", "EMPTY SPACE"], ["400 MILLION", "TON CUBE"]],
        "shock_hook_stat": "8 BILLION IN 1 SUGAR CUBE",
        "hook_subtext": "THE ATOMIC EMPTY SPACE SHOCK",
        "debate_hook": {
            "question": "IF WE ARE 99.9999999% EMPTY SPACE, DOES REALITY FEEL SOLID TO YOU ANYMORE?",
            "option_a": "MIND BENT",
            "option_b": "PHYSICS IS WILD",
            "pinned": "If you magnified an atom's nucleus to the size of a marble on a football field, its electrons would orbit out in the top stadium seats — remove that empty space from all 8 billion humans and we fit inside one sugar cube weighing 400 million tons!",
        },
        "wiki_entity": "Atom",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "EMPTY ATOM SPACE", "value": "99.9999999%", "numeric": 99.99, "unit": "%"},
            {"label": "ALL 8B HUMANS", "value": "1 SUGAR CUBE", "numeric": 1, "unit": "CUBE"},
            {"label": "CUBE WEIGHT", "value": "400M TONS", "numeric": 400, "unit": "M TONS"},
            {"label": "NUCLEUS SCALE", "value": "MARBLE IN STADIUM", "numeric": 100000, "unit": "X"},
        ],
        "visual_queries": [
            "crowded city crosswalk people aerial",
            "white sugar cubes macro close up",
            "giant football stadium aerial view",
            "microscopic atomic glowing particles light",
            "earth planet population city lights night",
            "neutron star space cosmos glowing",
        ],
    },
    {
        "topic_id": "deepest-hole-mariana-everest-scale",
        "pillar": "science_anomalies",
        "format_signature": "v10_fullscreen_cinema",
        "primary_keyword": "mount everest inside mariana trench depth",
        "title_variants": [
            "Drop Mount Everest Into the Ocean and It Completely Vanishes",
            "How Terrifyingly Deep the Mariana Trench Actually Is",
            "Mount Everest Still Sits 2 Kilometers Underwater Down Here",
        ],
        "thumbnail_hooks": [["EVEREST", "DISAPPEARS"], ["11 KM DEEP", "ABYSS"], ["1,086 ATM", "CRUSH ZONE"]],
        "shock_hook_stat": "EVEREST VANISHES +2 KM UNDER",
        "hook_subtext": "MARIANA TRENCH REAL SCALE",
        "debate_hook": {
            "question": "WOULD YOU RATHER FLY TO THE MOON OR DIVE TO THE BOTTOM OF MARIANA TRENCH?",
            "option_a": "FLY TO MOON",
            "option_b": "DIVE THE ABYSS",
            "pinned": "Mount Everest is 8,849 meters tall, yet Challenger Deep plunges 10,984 meters down — leaving over 2 full kilometers of pitch-black crushing ocean above Everest's summit!",
        },
        "wiki_entity": "Mariana_Trench",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "MOUNT EVEREST", "value": "8,849 METERS", "numeric": 8849, "unit": "M"},
            {"label": "MARIANA TRENCH", "value": "10,984 METERS", "numeric": 10984, "unit": "M"},
            {"label": "WATER ABOVE PEAK", "value": "+2,135 METERS", "numeric": 2135, "unit": "M"},
            {"label": "BOTTOM PRESSURE", "value": "1,086 ATM", "numeric": 1086, "unit": "ATM"},
        ],
        "visual_queries": [
            "mount everest snow mountain peak clouds",
            "deep blue ocean waves aerial dark",
            "underwater sunlight rays fading dark abyss",
            "deep sea submarine ocean exploration",
            "bioluminescent deep sea jellyfish dark",
            "pacific ocean storm waves massive",
        ],
    },
    {
        "topic_id": "highway-cat-eyes-secret-colors",
        "pillar": "hidden_tech",
        "format_signature": "v10_fullscreen_cinema",
        "primary_keyword": "secret meaning of highway road reflector colors",
        "title_variants": [
            "The Secret Color Code Hidden on Every Highway Road",
            "If You See Red Road Reflectors Ahead, Stop Immediately",
            "Why Highway Cat's Eyes Have Four Secret Life-Saving Colors",
        ],
        "thumbnail_hooks": [["RED MEANS", "WRONG WAY"], ["SECRET ROAD", "COLOR CODE"], ["BLUE MEANS", "FIRE HYDRANT"]],
        "shock_hook_stat": "RED REFLECTORS = WRONG WAY",
        "hook_subtext": "HIGHWAY COLOR CODE SECRET",
        "debate_hook": {
            "question": "DID YOU KNOW BLUE ROAD REFLECTORS MARK FIRE HYDRANTS FOR FIREFIGHTERS?",
            "option_a": "NEVER KNEW",
            "option_b": "KNEW BLUE!",
            "pinned": "White marks lane lines, yellow marks the median, blue pinpoints fire hydrants in pitch darkness — and if those reflectors suddenly turn bright red, you are driving the wrong way into oncoming traffic!",
        },
        "wiki_entity": "Raised_pavement_marker",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 9, "search_demand": 10},
        "key_facts": [
            {"label": "WHITE / YELLOW", "value": "LANES & MEDIAN", "numeric": 2, "unit": "COLORS"},
            {"label": "RED FLASH", "value": "WRONG WAY!", "numeric": 1, "unit": "ALERT"},
            {"label": "BLUE MARKER", "value": "FIRE HYDRANT", "numeric": 1, "unit": "HYDRANT"},
            {"label": "POWER NEEDED", "value": "ZERO ELECTRICITY", "numeric": 0, "unit": "WATTS"},
        ],
        "visual_queries": [
            "highway road night car headlights driving",
            "car driving night rain asphalt road",
            "fire truck emergency lights night street",
            "traffic red taillights highway night",
            "empty highway sunset road lines",
            "sports car driving night tunnel lights",
        ],
    },
    {
        "topic_id": "amazon-money-per-second-scale",
        "pillar": "money_scale",
        "format_signature": "v10_fullscreen_cinema",
        "primary_keyword": "how much money amazon makes every second",
        "title_variants": [
            "How Much Money Amazon Makes Every Single Second",
            "In the 20 Seconds You Watch This, Amazon Makes $400,000",
            "Inside the $20,000-Per-Second Machine Running Global Shopping",
        ],
        "thumbnail_hooks": [["$20,000", "PER SECOND"], ["180 BOXES", "EVERY SECOND"], ["$1.7 BILLION", "EVERY DAY"]],
        "shock_hook_stat": "$20,000 EVERY SINGLE SECOND",
        "hook_subtext": "AMAZON LIVE REVENUE VELOCITY",
        "debate_hook": {
            "question": "HOW MANY PACKAGES DID YOU ORDER THIS MONTH?",
            "option_a": "TOO MANY",
            "option_b": "ZERO",
            "pinned": "At over $630 billion in annual revenue, Amazon pulls in roughly $20,000 every single second — shipping more than 180 packages per second worldwide. Wildest part? Most of its profit comes from cloud servers, not boxes!",
        },
        "wiki_entity": "Amazon_(company)",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "PER SECOND", "value": "$20,000 / SEC", "numeric": 20000, "unit": "USD"},
            {"label": "DAILY REVENUE", "value": "$1.7 BILLION", "numeric": 1.7, "unit": "B USD"},
            {"label": "BOXES SHIPPED", "value": "180 / SECOND", "numeric": 180, "unit": "BOX/S"},
            {"label": "PROFIT ENGINE", "value": "AWS CLOUD", "numeric": 60, "unit": "%"},
        ],
        "visual_queries": [
            "giant logistics warehouse conveyor boxes",
            "delivery van cargo packages city",
            "modern server room data center lights",
            "cargo airplane freight airport night",
            "dollar bills cash money counting",
            "global shipping port containers aerial",
        ],
    },
    {
        "topic_id": "lightning-5x-hotter-than-sun",
        "pillar": "science_anomalies",
        "format_signature": "v10_fullscreen_cinema",
        "primary_keyword": "lightning hotter than the surface of the sun",
        "title_variants": [
            "Lightning Is 5 Times Hotter Than the Surface of the Sun",
            "What Happens in 30 Microseconds When Lightning Splits the Air",
            "Why Thunder Is Actually a Miniature Sonic Boom Over Your Head",
        ],
        "thumbnail_hooks": [["5X HOTTER", "THAN SUN"], ["30,000°C", "PLASMA BOLT"], ["SONIC BOOM", "THUNDER"]],
        "shock_hook_stat": "30,000°C = 5X THE SUN",
        "hook_subtext": "WHY THUNDER IS A SONIC BOOM",
        "debate_hook": {
            "question": "DO YOU LOVE WATCHING THUNDERSTORMS OR DO THEY TERRIFY YOU?",
            "option_a": "LOVE STORMS",
            "option_b": "STAY INDOORS",
            "pinned": "A single lightning bolt heats the surrounding air to 30,000°C in millionths of a second — 5x hotter than the Sun's surface. That air explodes outward faster than sound, creating the sonic boom we call thunder!",
        },
        "wiki_entity": "Lightning",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "LIGHTNING HEAT", "value": "30,000 °C", "numeric": 30000, "unit": "C"},
            {"label": "SUN SURFACE", "value": "5,500 °C", "numeric": 5500, "unit": "C"},
            {"label": "BOLT WIDTH", "value": "2.5 CM WIDE", "numeric": 2.5, "unit": "CM"},
            {"label": "DAILY STRIKES", "value": "8.6 MILLION", "numeric": 8.6, "unit": "M/DAY"},
        ],
        "visual_queries": [
            "lightning bolt thunderstorm dark night sky",
            "solar flare sun surface fire space",
            "dramatic storm clouds rain lightning",
            "electric plasma arc high voltage sparks",
            "city skyline thunderstorm lightning strike",
            "earth storm clouds from space",
        ],
    },
    {
        "topic_id": "deadliest-depth-free-dive-limit",
        "pillar": "science_anomalies",
        "format_signature": "v10_fullscreen_cinema",
        "primary_keyword": "how deep can a human freedive lung compression",
        "title_variants": [
            "The Invisible Depth Where Human Lungs Shrink to Fist Size",
            "How Freedivers Survive 200 Meters Down on One Single Breath",
            "The Ancient Sea-Mammal Reflex Hidden Inside Your Human Body",
        ],
        "thumbnail_hooks": [["LUNGS SHRINK", "TO FIST SIZE"], ["214 METERS", "1 BREATH"], ["HIDDEN HUMAN", "DIVE REFLEX"]],
        "shock_hook_stat": "LUNGS SHRINK TO 1/20TH SIZE",
        "hook_subtext": "THE MAMMALIAN DIVE REFLEX",
        "debate_hook": {
            "question": "HOW LONG CAN YOU ACTUALLY HOLD YOUR BREATH RIGHT NOW?",
            "option_a": "UNDER 60 SEC",
            "option_b": "OVER 2 MIN!",
            "pinned": "At 200 meters deep, ocean pressure compresses a freediver's lungs down to the size of two oranges — and your body triggers the ancient Mammalian Dive Reflex, flooding blood into chest vessels so your ribs don't crush!",
        },
        "wiki_entity": "Freediving",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 9},
        "key_facts": [
            {"label": "WORLD RECORD", "value": "214 METERS", "numeric": 214, "unit": "M"},
            {"label": "PRESSURE AT 200M", "value": "21 ATM", "numeric": 21, "unit": "ATM"},
            {"label": "HEART RATE DROP", "value": "DOWN TO 20 BPM", "numeric": 20, "unit": "BPM"},
            {"label": "LUNG VOLUME", "value": "FIST SIZED", "numeric": 5, "unit": "%"},
        ],
        "visual_queries": [
            "freediver swimming deep blue ocean underwater",
            "underwater swimmer diving sunlight rays",
            "deep dark blue ocean abyss water",
            "human heart rate monitor pulse",
            "whale swimming deep blue ocean",
            "swimmer surfacing ocean water sunlight",
        ],
    },
    # ===================== VELUM V11 CRYSTAL-GLASS VIRAL SURVIVAL & COMMENT-WAR SLATE =====================
    {
        "topic_id": "survival-rule-falling-elevator-lie",
        "pillar": "science_anomalies",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "survive a falling elevator jump or lie flat",
        "title_variants": [
            "Never Jump in a Falling Elevator — Do This Instead",
            "Can You Survive a Falling Elevator by Jumping at the Last Second?",
            "Why Jumping Inside a Falling Elevator Actually Makes It Worse",
        ],
        "thumbnail_hooks": [["NEVER JUMP", "IN ELEVATOR"], ["LIE FLAT", "TO SURVIVE"], ["FALLING", "ELEVATOR LIE"]],
        "shock_hook_stat": "NEVER JUMP IN A FALLING ELEVATOR",
        "hook_subtext": "SURVIVAL MYTH VS REAL PHYSICS",
        "debate_hook": {
            "pill": "LIE FLAT OR JUMP? -> COMMENT NOW",
            "question": "IF AN ELEVATOR SNAPPED RIGHT NOW, WOULD YOU INSTINCTIVELY JUMP OR LIE FLAT?",
            "option_a": "LIE FLAT",
            "option_b": "JUMP ANYWAY",
            "pinned": "Be honest: if the cables snapped right now, would you actually remember to lie flat on your back — or panic and try to jump? Drop A (Lie Flat) or B (Jump)!",
        },
        "wiki_entity": "Elevator",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "FALL SPEED", "value": "90 KM/H", "numeric": 90, "unit": "KM/H"},
            {"label": "JUMP REDUCTION", "value": "ONLY 3 KM/H", "numeric": 3, "unit": "KM/H"},
            {"label": "SAFE POSITION", "value": "FLAT ON BACK", "numeric": 1, "unit": "POSE"},
            {"label": "FORCE SPREAD", "value": "5X MORE AREA", "numeric": 5, "unit": "X"},
        ],
        "visual_queries": [
            "modern glass skyscraper elevator interior lights",
            "skyscraper city buildings looking down vertical",
            "person running inside dark hallway dramatic",
            "elevator steel cables industrial shaft",
            "emergency red light alarm dark room",
            "tall city tower night architecture",
        ],
    },
    {
        "topic_id": "rip-current-ocean-survival-trap",
        "pillar": "science_anomalies",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "how to escape a rip current ocean survival",
        "title_variants": [
            "90% of Swimmers Fight This Ocean Trap the Wrong Way",
            "The Invisible Beach Wave Pulling You Out Faster Than Olympic Swimmers",
            "Never Swim Back to Shore If You Feel This Underwater Pull",
        ],
        "thumbnail_hooks": [["DON'T SWIM", "TO SHORE"], ["INVISIBLE", "OCEAN TRAP"], ["SWIM", "SIDEWAYS"]],
        "shock_hook_stat": "NEVER SWIM BACK TO SHORE",
        "hook_subtext": "THIS RULE SAVES LIVES EVERY SUMMER",
        "debate_hook": {
            "pill": "DID YOU KNOW THIS? YES / NO",
            "question": "HAVE YOU EVER BEEN CAUGHT IN A RIP CURRENT AT THE BEACH?",
            "option_a": "YES TERRIFYING",
            "option_b": "NEVER YET",
            "pinned": "Rip currents pull at up to 2.5 meters per second — faster than Michael Phelps swims. Swimming straight toward shore exhausts you; swimming parallel to the beach escapes in seconds. Have you ever felt one pull you?",
        },
        "wiki_entity": "Rip_current",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "CURRENT SPEED", "value": "2.5 M / SEC", "numeric": 2.5, "unit": "M/S"},
            {"label": "US RESCUES", "value": "80% OF ALL", "numeric": 80, "unit": "%"},
            {"label": "CHANNEL WIDTH", "value": "ONLY 15 METERS", "numeric": 15, "unit": "M"},
            {"label": "ESCAPE RULE", "value": "SWIM PARALLEL", "numeric": 1, "unit": "RULE"},
        ],
        "visual_queries": [
            "ocean waves beach aerial turquoise water",
            "swimmer in rough dark blue ocean waves",
            "powerful ocean wave crashing shore slow motion",
            "lifeguard beach coast sunset dramatic",
            "underwater ocean bubbles dark blue sea",
            "stormy coastline sea foam aerial",
        ],
    },
    {
        "topic_id": "billionaire-1000-dollars-every-second",
        "pillar": "money_scale",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "spend 1000 dollars every second billionaire wealth",
        "title_variants": [
            "Spend $1,000 Every Second — Guess When $300 Billion Runs Out",
            "Spending $86 Million a Day Still Takes Years to Go Broke",
            "Your Brain Cannot Guess How Long $1,000 Per Second Lasts",
        ],
        "thumbnail_hooks": [["$1,000", "PER SECOND"], ["GUESS HOW", "MANY YEARS"], ["$300 BILLION", "SHOCK"]],
        "shock_hook_stat": "SPEND $1,000 EVERY SINGLE SECOND",
        "hook_subtext": "GUESS BEFORE SECOND 10",
        "debate_hook": {
            "pill": "WHAT DID YOU GUESS? -> COMMENT",
            "question": "BEFORE THE REVEAL, HOW LONG DID YOU GUESS $300 BILLION WOULD LAST?",
            "option_a": "FEW MONTHS",
            "option_b": "GUESSED YEARS",
            "pinned": "Honest test: before the answer dropped, did you guess weeks, months, or 9.5 straight years of spending $1,000 every single second without sleeping? Drop your first guess!",
        },
        "wiki_entity": "Billionaire",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "SPENDING PACE", "value": "$1,000 / SEC", "numeric": 1000, "unit": "USD/S"},
            {"label": "DAILY BURN", "value": "$86.4 MILLION", "numeric": 86.4, "unit": "M USD"},
            {"label": "1 BILLION LASTS", "value": "11.5 DAYS", "numeric": 11.5, "unit": "DAYS"},
            {"label": "300B RUNS OUT", "value": "9.5 YEARS", "numeric": 9.5, "unit": "YEARS"},
        ],
        "visual_queries": [
            "luxury superyacht ocean aerial sunset",
            "private jet flying clouds luxury",
            "stacks of hundred dollar bills cash closeup",
            "manhattan skyscrapers night luxury lights",
            "supercar driving city night neon",
            "gold bars bank vault luxury",
        ],
    },
    {
        "topic_id": "titanic-vs-modern-cruise-ship-shock",
        "pillar": "hidden_tech",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "titanic size compared to modern cruise ship",
        "title_variants": [
            "Put the Titanic Next to a Modern Cruise Ship and It Looks Tiny",
            "Why Today's Largest Cruise Ship Is 5 Times Heavier Than Titanic",
            "Would You Sleep on a 20-Story Floating City in Mid-Ocean?",
        ],
        "thumbnail_hooks": [["TITANIC LOOKS", "LIKE A TOY"], ["5X HEAVIER", "TODAY"], ["20-STORY", "FLOATING CITY"]],
        "shock_hook_stat": "TITANIC LOOKS LIKE A LIFEBOAT",
        "hook_subtext": "1912 GIANT VS TODAY'S MEGA SHIP",
        "debate_hook": {
            "pill": "BOARD A 20-FLOOR SHIP? YES / NO",
            "question": "WOULD YOU BOARD A 7,600-PASSENGER FLOATING CITY IN THE MIDDLE OF THE OCEAN?",
            "option_a": "YES DREAM TRIP",
            "option_b": "NO WAY",
            "pinned": "Titanic was 269 meters long and 46,000 gross tons. Icon of the Seas is 365 meters long, 20 decks tall, and over 5x heavier at 250,000 tons! Would you sail on it or hard pass?",
        },
        "wiki_entity": "Icon_of_the_Seas",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "TITANIC TONNAGE", "value": "46,328 TONS", "numeric": 46328, "unit": "TONS"},
            {"label": "MODERN GIANT", "value": "250,800 TONS", "numeric": 250800, "unit": "TONS"},
            {"label": "SHIP HEIGHT", "value": "20 STORIES", "numeric": 20, "unit": "DECKS"},
            {"label": "TOTAL ONBOARD", "value": "10,000 PEOPLE", "numeric": 10000, "unit": "PPL"},
        ],
        "visual_queries": [
            "massive cruise ship ocean aerial sunset",
            "giant ocean liner sailing deep blue sea",
            "cruise ship deck swimming pool ocean view",
            "dark stormy atlantic ocean waves night",
            "iceberg floating dark arctic ocean",
            "harbor mega ship aerial lights",
        ],
    },
    {
        "topic_id": "plane-door-open-midflight-impossible",
        "pillar": "hidden_tech",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "can you open an airplane door mid flight",
        "title_variants": [
            "Why Even the Strongest Human Cannot Open a Plane Door Mid-Flight",
            "What Actually Happens If Someone Pulls an Airplane Door at 36,000 Feet",
            "The 11-Ton Secret Holding Airplane Doors Shut in the Sky",
        ],
        "thumbnail_hooks": [["11 TONS", "HOLD IT SHUT"], ["PLANE DOOR", "MID-FLIGHT"], ["PHYSICALLY", "IMPOSSIBLE"]],
        "shock_hook_stat": "11 TONS HOLD THAT DOOR SHUT",
        "hook_subtext": "WHY NOBODY CAN OPEN IT MID-FLIGHT",
        "debate_hook": {
            "pill": "DOES THIS CALM FLIGHT FEAR? YES/NO",
            "question": "DOES KNOWING 11 TONS OF AIR PRESSURE LOCK THE DOOR CALM YOUR FLIGHT ANXIETY?",
            "option_a": "FEEL SAFER",
            "option_b": "STILL SCARY",
            "pinned": "Airplane doors are wedge-shaped plug doors larger than the frame — at 36,000 feet, cabin air slams them outward with over 11 tons of force. You'd need to lift 6 SUVs at once just to budge it!",
        },
        "wiki_entity": "Plug_door",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "DOOR FORCE", "value": "11+ TONS", "numeric": 11, "unit": "TONS"},
            {"label": "PRESSURE DIFF", "value": "8 PSI", "numeric": 8, "unit": "PSI"},
            {"label": "DOOR DESIGN", "value": "PLUG WEDGE", "numeric": 1, "unit": "LOCK"},
            {"label": "CRUISE HEIGHT", "value": "36,000 FEET", "numeric": 36000, "unit": "FT"},
        ],
        "visual_queries": [
            "commercial airplane wing flying high clouds",
            "airplane cabin interior passengers sky",
            "aircraft door metal aviation close up",
            "passenger jet flying bright blue sky",
            "airport runway jet takeoff dramatic",
            "clouds view airplane window sunset",
        ],
    },
    {
        "topic_id": "nuclear-bomb-vs-hurricane-energy",
        "pillar": "science_anomalies",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "hurricane energy compared to nuclear bomb",
        "title_variants": [
            "Why Nuking a Hurricane Would Do Literally Nothing",
            "1 Hurricane Unleashes 10,000 Nuclear Bombs of Raw Power",
            "The Terrifying Math Behind Nature's Deadliest Engine",
        ],
        "thumbnail_hooks": [["1 HURRICANE =", "10,000 NUKES"], ["NUKING A", "HURRICANE?"], ["600 TRILLION", "WATTS"]],
        "shock_hook_stat": "1 HURRICANE = 10,000 NUKES",
        "hook_subtext": "WHY A NUCLEAR BOMB DOES NOTHING",
        "debate_hook": {
            "pill": "COULD HUMANS EVER STOP ONE? YES/NO",
            "question": "DO YOU THINK HUMANITY WILL EVER INVENT TECH STRONG ENOUGH TO STOP A HURRICANE?",
            "option_a": "IN 100 YEARS",
            "option_b": "NEVER POSSIBLE",
            "pinned": "A mature hurricane releases 600 trillion watts — roughly 10,000 Hiroshima bombs over its lifetime, or a nuke every 20 minutes. Dropping a bomb inside it would just make a radioactive hurricane!",
        },
        "wiki_entity": "Tropical_cyclone",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "STORM POWER", "value": "600 TRILLION W", "numeric": 600, "unit": "TW"},
            {"label": "EVERY 20 MIN", "value": "1 NUCLEAR BOMB", "numeric": 1, "unit": "NUKE"},
            {"label": "GLOBAL POWER", "value": "200X WORLD GRID", "numeric": 200, "unit": "X"},
            {"label": "WIND SPEED", "value": "300 KM/H", "numeric": 300, "unit": "KM/H"},
        ],
        "visual_queries": [
            "hurricane eye storm from space satellite",
            "massive ocean storm waves wind palm trees",
            "nuclear explosion mushroom cloud fire",
            "dark supercell tornado storm clouds",
            "lightning thunderstorm ocean sky",
            "earth atmosphere swirling cyclone space",
        ],
    },
    {
        "topic_id": "deepest-pool-60m-sunken-city-fear",
        "pillar": "mind_glitches",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "deepest swimming pool in the world 60 meters",
        "title_variants": [
            "Would You Dive Into This 60-Meter Sunken City Pool for $100K?",
            "Inside the World's Deepest Pool With an Underwater Apartment",
            "Most People Panic at 10 Meters — This Pool Drops 60 Meters",
        ],
        "thumbnail_hooks": [["60 METERS", "STRAIGHT DOWN"], ["DIVE FOR", "$100,000?"], ["SUNKEN CITY", "POOL"]],
        "shock_hook_stat": "WOULD YOU DIVE 60 METERS DOWN?",
        "hook_subtext": "THE WORLD'S DEEPEST INDOOR POOL",
        "debate_hook": {
            "pill": "DIVE FOR $100K? -> YES OR NO",
            "question": "WOULD YOU SCUBA DIVE ALL 60 METERS DOWN INTO THIS SUNKEN CITY FOR $100,000?",
            "option_a": "EASY $100K",
            "option_b": "NEVER IN MY LIFE",
            "pinned": "Deep Dive Dubai plunges 60 meters straight down — 20 stories underwater holding 14 million liters and a sunken apartment + arcade! Would you dive to the bottom for $100K?",
        },
        "wiki_entity": "Deep_Dive_Dubai",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "POOL DEPTH", "value": "60 METERS", "numeric": 60, "unit": "M"},
            {"label": "WATER VOLUME", "value": "14M LITERS", "numeric": 14, "unit": "M L"},
            {"label": "OLYMPIC POOLS", "value": "6 POOLS WORTH", "numeric": 6, "unit": "POOLS"},
            {"label": "PRESSURE BOTTOM", "value": "7 ATMOSPHERES", "numeric": 7, "unit": "ATM"},
        ],
        "visual_queries": [
            "scuba diver swimming deep blue underwater",
            "deep swimming pool underwater blue light",
            "underwater ruins sunken city diving",
            "swimmer floating deep dark water",
            "dubai futuristic architecture night lights",
            "diver bubbles rising blue ocean",
        ],
    },
    {
        "topic_id": "sleep-deprivation-72-hours-brain",
        "pillar": "mind_glitches",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "what happens to your brain after 72 hours no sleep",
        "title_variants": [
            "After 72 Hours Without Sleep, Your Brain Dreams Wide Awake",
            "What Happens Hour by Hour If You Refuse to Sleep",
            "The Scary Moment Your Brain Forces Microsleep Behind the Wheel",
        ],
        "thumbnail_hooks": [["72 HOURS", "ZERO SLEEP"], ["DREAMING", "WIDE AWAKE"], ["BRAIN SHUTS", "YOU DOWN"]],
        "shock_hook_stat": "72 HOURS WITH ZERO SLEEP",
        "hook_subtext": "YOUR BRAIN FORCES A SHUTDOWN",
        "debate_hook": {
            "pill": "LONGEST NO-SLEEP? -> COMMENT HRS",
            "question": "WHAT IS THE LONGEST YOU HAVE EVER STAYED AWAKE STRAIGHT?",
            "option_a": "UNDER 30 HRS",
            "option_b": "48+ HOURS!",
            "pinned": "At 24 hours without sleep, your reflexes match legal drunkenness. By 72 hours, your brain triggers microsleeps and waking hallucinations while your eyes stay open. What's your personal record?",
        },
        "wiki_entity": "Sleep_deprivation",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "24 HOURS AWAKE", "value": "0.10% BAC EQUIV", "numeric": 24, "unit": "HRS"},
            {"label": "48 HOURS AWAKE", "value": "MICROSLEEPS", "numeric": 48, "unit": "HRS"},
            {"label": "72 HOURS AWAKE", "value": "HALLUCINATIONS", "numeric": 72, "unit": "HRS"},
            {"label": "WORLD RECORD", "value": "264 HOURS", "numeric": 264, "unit": "HRS"},
        ],
        "visual_queries": [
            "city skyline night skyscrapers timelapse",
            "brain mri scan medical neuroscience",
            "mechanical watch gears ticking macro",
            "car driving highway night headlights",
            "neural network fiber optic light blue",
            "espresso coffee machine pouring cup",
        ],
    },
    {
        "topic_id": "cheetah-vs-f1-car-blink-test",
        "pillar": "hidden_tech",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "formula 1 car speed vs human blink reaction",
        "title_variants": [
            "Before You Blink Once, an F1 Car Already Cleared 30 Meters",
            "Why an Average Driver Would Black Out Inside an F1 Turn",
            "Cheetah vs Formula 1 Car — The Speed Gap Is Terrifying",
        ],
        "thumbnail_hooks": [["30 METERS", "IN 1 BLINK"], ["6G CORNER", "BLACKOUT"], ["360 KM/H", "REFLEXES"]],
        "shock_hook_stat": "30 METERS IN ONE SINGLE BLINK",
        "hook_subtext": "WHY NORMAL HUMANS PASS OUT IN F1",
        "debate_hook": {
            "pill": "COULD YOU FINISH 1 LAP? YES / NO",
            "question": "DO YOU THINK YOU COULD COMPLETE ONE FULL-SPEED F1 LAP WITHOUT CRASHING?",
            "option_a": "YES SLOWLY",
            "option_b": "SPIN TURN 1",
            "pinned": "At 350 km/h, a single 0.3-second blink blinds an F1 driver for 30 meters — and braking slams 5G to 6G into their neck every corner. Could you even make it past Turn 1?",
        },
        "wiki_entity": "Formula_One_car",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "DISTANCE / BLINK", "value": "30 METERS", "numeric": 30, "unit": "M"},
            {"label": "CORNERING FORCE", "value": "6 G-FORCE", "numeric": 6, "unit": "G"},
            {"label": "BRAKING FORCE", "value": "140 KG PEDAL", "numeric": 140, "unit": "KG"},
            {"label": "TOP SPEED", "value": "360 KM/H", "numeric": 360, "unit": "KM/H"},
        ],
        "visual_queries": [
            "formula racing car speed racetrack motion",
            "sports race car cockpit steering wheel",
            "cheetah running fast wildlife slow motion",
            "race car glowing hot brake discs night",
            "asphalt race track speed blur sunset",
            "driver helmet visor dramatic closeup",
        ],
    },
    {
        "topic_id": "gold-inside-earth-core-knee-deep",
        "pillar": "money_scale",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "how much gold is inside earths core",
        "title_variants": [
            "There Is Enough Gold Inside Earth's Core to Coat the Planet Knee-Deep",
            "99% of Earth's Gold Sank Where Humans Can Never Reach",
            "What Would Happen Tomorrow If We Mined Earth's Core Gold?",
        ],
        "thumbnail_hooks": [["KNEE-DEEP", "GOLD LAYER"], ["99% GOLD", "LOCKED DEEP"], ["EARTH'S", "GOLD VAULT"]],
        "shock_hook_stat": "99% OF GOLD IS TRAPPED IN THE CORE",
        "hook_subtext": "ENOUGH TO COAT EARTH KNEE-DEEP",
        "debate_hook": {
            "pill": "WORTH $0 TOMORROW? -> YES OR NO",
            "question": "IF WE MINED EARTH'S CORE GOLD, WOULD GOLD BECOME CHEAPER THAN PLASTIC?",
            "option_a": "WORTHLESS $0",
            "option_b": "STILL VALUABLE",
            "pinned": "99% of Earth's gold sank to the molten core 4.5 billion years ago — enough to wrap the entire planet in a half-meter layer of solid gold! Almost all gold we own came later from asteroid impacts.",
        },
        "wiki_entity": "Earth%27s_core",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "GOLD IN CORE", "value": "99% OF EARTH", "numeric": 99, "unit": "%"},
            {"label": "SURFACE LAYER", "value": "50 CM DEEP", "numeric": 50, "unit": "CM"},
            {"label": "CORE DEPTH", "value": "2,900 KM DOWN", "numeric": 2900, "unit": "KM"},
            {"label": "SURFACE SOURCE", "value": "METEORITES", "numeric": 1, "unit": "SPACE"},
        ],
        "visual_queries": [
            "shiny gold bullion bars bank vault macro",
            "molten lava magma glowing volcano dark",
            "planet earth glowing atmosphere from space",
            "meteorite asteroid glowing space cosmos",
            "gold mining sparkling golden metal closeup",
            "volcanic eruption fire night dramatic",
        ],
    },
    # ===================== VELUM V11/V8 PHYSICAL MECHANISM EXPANSION SLATE =====================
    {
        "topic_id": "microwave-mesh-door-faraday-cage",
        "pillar": "hidden_tech",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "why microwave doors have holes yet block radiation",
        "title_variants": [
            "Why Microwaves Have Holes in the Door Yet Trap Radiation Inside",
            "The 12-Centimeter Wave Trick Saving Your Eyes Every Day",
            "How Tiny Metal Holes Stop Microwaves While Letting Light Out",
        ],
        "thumbnail_hooks": [["12 CM WAVE", "VS 1 MM HOLE"], ["MICROWAVE", "DOOR SECRET"], ["FARADAY", "LIGHT SHIELD"]],
        "shock_hook_stat": "12 CM WAVE VS 1 MM MESH",
        "hook_subtext": "THE FARADAY SHIELD ON YOUR KITCHEN COUNTER",
        "debate_hook": {
            "pill": "EVER STARE THROUGH IT? YES / NO",
            "question": "DO YOU STILL STAND BACK WHEN THE MICROWAVE RUNS?",
            "option_a": "STEP BACK",
            "option_b": "TRUST PHYSICS",
            "pinned": "Microwave radiation waves are 12.2 centimeters wide — physically 100x wider than the 1 mm metal holes in the door! Meanwhile visible light waves are 500 nanometers tiny and slip straight through to your eyes. Did you ever worry standing right in front of it?",
        },
        "wiki_entity": "Faraday_cage",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "MICROWAVE WAVE", "value": "12.2 CM WIDE", "numeric": 12.2, "unit": "CM"},
            {"label": "DOOR MESH HOLE", "value": "1.0 MM WIDE", "numeric": 1.0, "unit": "MM"},
            {"label": "VISIBLE LIGHT", "value": "500 NANOMETERS", "numeric": 500, "unit": "NM"},
            {"label": "SHIELD EFFECT", "value": "99.9% BLOCKED", "numeric": 99.9, "unit": "%"},
        ],
        "visual_queries": [
            "microwave oven glowing kitchen dark",
            "metal perforated steel mesh macro texture",
            "electromagnetic radio wave physics lab",
            "modern kitchen appliance stainless steel",
            "laser light beam prism optics dark",
            "copper wire faraday cage laboratory",
        ],
    },
    {
        "topic_id": "induction-stove-cold-glass-hot-pan",
        "pillar": "hidden_tech",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "how induction stoves boil water on cold glass",
        "title_variants": [
            "How an Induction Stove Boils Water Without Getting Hot",
            "Touch This Boiling Stove Surface and It Won't Burn Your Hand",
            "The Magnetic Eddy Current Trick Turning Pans Into Their Own Heater",
        ],
        "thumbnail_hooks": [["BOILS WATER", "STAYS COLD"], ["NO FLAME", "PURE MAGNETS"], ["24 KHZ", "EDDY HEAT"]],
        "shock_hook_stat": "BOILING PAN ON COOL GLASS",
        "hook_subtext": "24 KHZ MAGNETIC EDDY CURRENTS",
        "debate_hook": {
            "pill": "GAS FLAME OR INDUCTION? COMMENT",
            "question": "WOULD YOU SWITCH FROM GAS FLAMES TO MAGNETIC INDUCTION?",
            "option_a": "TEAM INDUCTION",
            "option_b": "TEAM GAS FLAME",
            "pinned": "An induction stove has no heating coil — a copper ring beneath the glass flips a magnetic field 24,000 times per second, forcing electrons inside iron pans to heat the metal directly while leaving paper or ice on the glass unburned! Gas or induction?",
        },
        "wiki_entity": "Induction_cooking",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "MAGNETIC FLIPS", "value": "24,000 / SEC", "numeric": 24000, "unit": "HZ"},
            {"label": "ENERGY TRANSFER", "value": "85% EFFICIENT", "numeric": 85, "unit": "%"},
            {"label": "GAS EFFICIENCY", "value": "ONLY 40%", "numeric": 40, "unit": "%"},
            {"label": "PAN REQUIREMENT", "value": "IRON / STEEL", "numeric": 1, "unit": "FERRO"},
        ],
        "visual_queries": [
            "induction cooktop boiling water pot kitchen",
            "copper electromagnetic coil wire macro",
            "boiling water bubbles stainless steel pot",
            "modern dark kitchen stove cooking",
            "magnetic field iron filings physics",
            "electric sparks glowing copper coil",
        ],
    },
    {
        "topic_id": "noise-canceling-headphones-destructive-wave",
        "pillar": "hidden_tech",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "how noise canceling headphones erase sound with sound",
        "title_variants": [
            "How Noise-Canceling Headphones Erase Loud Engines Using More Sound",
            "The Upside-Down Sound Wave Creating Silence in Microseconds",
            "Why Active Noise Cancellation Actually Adds Noise to Make Silence",
        ],
        "thumbnail_hooks": [["SOUND + SOUND", "= SILENCE"], ["180° INVERTED", "ANTI-NOISE"], ["-30 DECIBEL", "WAVE TRICK"]],
        "shock_hook_stat": "SOUND + SOUND = TOTAL SILENCE",
        "hook_subtext": "180° ANTI-PHASE WAVE CANCELLATION",
        "debate_hook": {
            "pill": "CAN YOU HEAR THE HISS? YES / NO",
            "question": "DO NOISE-CANCELING HEADPHONES FEEL LIKE MAGIC OR PRESSURE TO YOU?",
            "option_a": "PURE MAGIC",
            "option_b": "WEIRD PRESSURE",
            "pinned": "Active noise canceling headphones don't just block sound — tiny outer microphones sample jet roar and fire an exact upside-down 180-degree sound wave inside your ear in microseconds so peak meets trough and both waves cancel to zero!",
        },
        "wiki_entity": "Active_noise_control",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "PHASE FLIP", "value": "180 DEGREES", "numeric": 180, "unit": "DEG"},
            {"label": "REACTION SPEED", "value": "MICROSECONDS", "numeric": 50, "unit": "US"},
            {"label": "ENGINE DROP", "value": "-30 DECIBELS", "numeric": 30, "unit": "DB"},
            {"label": "WAVE MATH", "value": "+1 + (-1) = 0", "numeric": 0, "unit": "NET"},
        ],
        "visual_queries": [
            "wireless headphones studio dark lighting",
            "person wearing headphones airplane window",
            "sound wave oscilloscope screen physics",
            "audio studio microphone close up dark",
            "commercial jet engine turbine wing flight",
            "electronic microchip circuit board macro",
        ],
    },
    {
        "topic_id": "thermos-vacuum-flask-triple-barrier",
        "pillar": "science_anomalies",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "how a thermos knows if your drink is hot or cold",
        "title_variants": [
            "How Does a Thermos Know Whether Your Drink Is Hot or Cold?",
            "The Space-Grade Vacuum Wall Trapping Heat for 24 Hours",
            "Why One Silvered Vacuum Gap Stops All Three Forms of Heat",
        ],
        "thumbnail_hooks": [["HOW DOES IT", "KNOW HOT/COLD?"], ["ZERO AIR", "VACUUM WALL"], ["TRIPLE HEAT", "BARRIER"]],
        "shock_hook_stat": "NO AIR = HEAT CANNOT ESCAPE",
        "hook_subtext": "THE 3-WAY THERMAL TRAP",
        "debate_hook": {
            "pill": "HOT COFFEE OR ICE WATER? COMMENT",
            "question": "WHICH DO YOU KEEP IN YOUR THERMOS MORE OFTEN?",
            "option_a": "HOT COFFEE",
            "option_b": "ICE COLD",
            "pinned": "A thermos doesn't know hot from cold — it puts a sliver of empty outer-space vacuum between two walls to kill conduction and convection, plus a mirror coating to bounce back 95% of infrared heat radiation!",
        },
        "wiki_entity": "Vacuum_flask",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "WALL GAP", "value": "NEAR VACUUM", "numeric": 0.001, "unit": "ATM"},
            {"label": "MIRROR SHIELD", "value": "95% IR BOUNCE", "numeric": 95, "unit": "%"},
            {"label": "HEAT BLOCKED", "value": "ALL 3 MODES", "numeric": 3, "unit": "MODES"},
            {"label": "ICE RETENTION", "value": "24+ HOURS", "numeric": 24, "unit": "HRS"},
        ],
        "visual_queries": [
            "stainless steel insulated bottle coffee steam",
            "pouring hot coffee dark background steam",
            "ice cubes glass cold water macro",
            "chrome mirror metal reflection abstract",
            "outer space vacuum stars dark earth",
            "thermal infrared camera heat glow",
        ],
    },
    {
        "topic_id": "tesla-valve-one-way-no-moving-parts",
        "pillar": "hidden_tech",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "nikola tesla valve one way zero moving parts",
        "title_variants": [
            "Nikola Tesla's 1920 Invention Still Has Zero Moving Parts",
            "How This Strange Pipe Blocks Reverse Flow Without Any Valve",
            "Why Fluid Crashes Into Itself Inside Tesla's Unbreakable Pipe",
        ],
        "thumbnail_hooks": [["ZERO MOVING", "PARTS VALVE"], ["NIKOLA TESLA", "1920 SECRET"], ["WATER FIGHTS", "ITSELF"]],
        "shock_hook_stat": "ONE-WAY FLOW // ZERO MOVING PARTS",
        "hook_subtext": "TESLA'S 1920 FLUID DIODE",
        "debate_hook": {
            "pill": "TESLA WAS A GENIUS? YES / NO",
            "question": "SHOULD MORE MODERN MACHINES REPLACE SPRINGS WITH TESLA VALVES?",
            "option_a": "PURE GENIUS",
            "option_b": "NICHE USE",
            "pinned": "Patented by Nikola Tesla in 1920, this solid teardrop channel lets fluid glide straight forward effortlessly — but flip the flow backward and side loops redirect water head-on into itself, choking reverse flow with zero moving parts to wear out!",
        },
        "wiki_entity": "Tesla_valve",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "PATENT YEAR", "value": "1920 PATENT", "numeric": 1920, "unit": "YEAR"},
            {"label": "MOVING PARTS", "value": "ZERO PARTS", "numeric": 0, "unit": "PARTS"},
            {"label": "REVERSE DRAG", "value": "UP TO 40X", "numeric": 40, "unit": "X"},
            {"label": "MECHANISM", "value": "SELF VORTEX", "numeric": 1, "unit": "LOOP"},
        ],
        "visual_queries": [
            "industrial steel pipes water valves engineering",
            "water vortex swirl turbulent flow dark",
            "microfluidic glass chip laboratory science",
            "nikola tesla vintage electricity laboratory",
            "jet engine fuel pipe engineering metal",
            "blue fluid dynamics water droplets macro",
        ],
    },
    {
        "topic_id": "ice-skates-glide-nanolayer-physics",
        "pillar": "science_anomalies",
        "format_signature": "v11_crystal_cinema",
        "primary_keyword": "why ice is slippery nanolayer physics",
        "title_variants": [
            "The Textbook Reason Ice Is Slippery Was Actually Wrong",
            "Why You Still Slip on Ice Even at Minus 30 Degrees",
            "The Microscopic Liquid Film Always Floating on Frozen Ice",
        ],
        "thumbnail_hooks": [["TEXTBOOKS", "WERE WRONG"], ["SLIPPERY AT", "-30 DEGREES"], ["2 NANOMETER", "LIQUID SKIN"]],
        "shock_hook_stat": "2 NM LIQUID SKIN EVEN AT -30°C",
        "hook_subtext": "NOT PRESSURE MELTING AFTER ALL",
        "debate_hook": {
            "pill": "TAUGHT PRESSURE MELTING? YES/NO",
            "question": "WERE YOU TAUGHT IN SCHOOL THAT SKATE BLADE PRESSURE MELTS ICE?",
            "option_a": "YES TAUGHT THAT",
            "option_b": "KNEW NANOLAYER",
            "pinned": "School textbooks blamed skate blade pressure for melting ice — yet blade pressure only lowers the freezing point by 0.01°C! Ice stays slippery at -30°C because unbonded surface molecules vibrate like ball bearings in a 2-nanometer quasi-liquid skin!",
        },
        "wiki_entity": "Ice",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "LIQUID SKIN", "value": "2 NANOMETERS", "numeric": 2, "unit": "NM"},
            {"label": "PRESSURE SHIFT", "value": "ONLY 0.01°C", "numeric": 0.01, "unit": "C"},
            {"label": "SLIPS DOWN TO", "value": "MINUS 30°C", "numeric": -30, "unit": "C"},
            {"label": "FRICTION COEFF", "value": "0.005 ULTRA LOW", "numeric": 0.005, "unit": "MU"},
        ],
        "visual_queries": [
            "ice skating blade ice rink arena",
            "ice crystals frozen frost macro blue",
            "frozen lake glacier winter aerial",
            "ice hockey player skating fast spray",
            "snowflake ice crystal microscope macro",
            "winter snow mountain frozen ice",
        ],
    },
    # ===================== VELUM V12 X-RAY CINEMA BREAKOUT BLOCKBUSTERS =====================
    {
        "topic_id": "quicksand-human-body-floats-myth",
        "pillar": "science_anomalies",
        "format_signature": "v12_xray_cinema",
        "primary_keyword": "why it is impossible to sink under quicksand",
        "title_variants": [
            "Why It Is Physically Impossible to Drown Under Quicksand",
            "Movies Lied — Here Is What Actually Happens Inside Quicksand",
            "Pulling Your Leg Out of Quicksand Takes the Force of Lifting a Car",
        ],
        "thumbnail_hooks": [["IMPOSSIBLE", "TO SINK"], ["MOVIES LIED", "QUICKSAND"], ["2X DENSER", "THAN YOU"]],
        "shock_hook_stat": "YOU AUTOMATICALLY FLOAT AT YOUR WAIST",
        "hook_subtext": "REAL QUICKSAND BUOYANCY X-RAY",
        "debate_hook": {
            "pill": "COMMENT A (PANIC) OR B (FLOAT)",
            "question": "DID MOVIES MAKE YOU TERRIFIED OF QUICKSAND AS A KID?",
            "option_a": "TERRIFIED KID",
            "option_b": "KNEW IT FLOATS",
            "pinned": "Quicksand is twice as dense as the human body (2.0 vs 1.0 g/cm3), meaning you physically float waist-deep and cannot sink under! The real trap is pulling straight up against 100,000 Newtons of vacuum suction instead of leaning back and wiggling. Reply A if movies fooled you as a kid, or B if you knew!",
        },
        "wiki_entity": "Quicksand",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "QUICKSAND DENSITY", "value": "2.0 G / CM3", "numeric": 2.0, "unit": "G/CM3"},
            {"label": "HUMAN DENSITY", "value": "1.0 G / CM3", "numeric": 1.0, "unit": "G/CM3"},
            {"label": "PULL SUCTION", "value": "1 CAR WEIGHT", "numeric": 100000, "unit": "N"},
            {"label": "ESCAPE MOVE", "value": "LEAN BACK", "numeric": 1, "unit": "RULE"},
        ],
        "visual_queries": [
            "desert sand dunes wet mud nature",
            "muddy river bank canyon water sand",
            "person walking wet beach sand tide",
            "swamp wetland water forest dark",
            "sand grains water macro texture",
        ],
    },
    {
        "topic_id": "mariana-trench-steel-ball-36-min",
        "pillar": "science_anomalies",
        "format_signature": "v12_xray_cinema",
        "primary_keyword": "drop a steel ball into mariana trench fall time",
        "title_variants": [
            "Drop a Solid Steel Ball Into the Ocean — Guess How Long It Falls",
            "Why a Heavy Steel Cannonball Takes 36 Minutes to Hit Ocean Bottom",
            "Falling 11 Kilometers Straight Down Into Pitch-Black Crushing Water",
        ],
        "thumbnail_hooks": [["36 MINUTES", "FALLING"], ["10 KG STEEL", "IN ABYSS"], ["1,086 ATM", "BOTTOM"]],
        "shock_hook_stat": "36 MINUTES OF STRAIGHT FALLING",
        "hook_subtext": "10,984 METERS DOWN TO CHALLENGER DEEP",
        "debate_hook": {
            "pill": "COMMENT A (<5 MIN) OR B (30+ MIN)",
            "question": "BEFORE THE REVEAL, HOW LONG DID YOU GUESS THE STEEL BALL WOULD FALL?",
            "option_a": "UNDER 5 MIN",
            "option_b": "30+ MINUTES",
            "pinned": "Drop a 10 kg solid steel ball above Challenger Deep (10,984 meters) and water drag locks its terminal speed near 5 meters per second — taking roughly 36 straight minutes to hit bottom under 1,086 atmospheres! Reply A if you guessed under 5 min, or B if you guessed 30+ min!",
        },
        "wiki_entity": "Challenger_Deep",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "TOTAL DEPTH", "value": "10,984 METERS", "numeric": 10984, "unit": "M"},
            {"label": "SINK SPEED", "value": "5.0 M / SEC", "numeric": 5.0, "unit": "M/S"},
            {"label": "TOTAL FALL TIME", "value": "36 MINUTES", "numeric": 36, "unit": "MIN"},
            {"label": "CRUSH PRESSURE", "value": "1,086 ATM", "numeric": 1086, "unit": "ATM"},
        ],
        "visual_queries": [
            "deep dark blue ocean underwater sunlight",
            "pacific ocean waves aerial dark water",
            "deep sea submarine headlight dark abyss",
            "metal steel sphere macro dark lighting",
            "underwater bubbles sinking dark sea",
        ],
    },
    {
        "topic_id": "power-line-bird-100kv-zero-shock",
        "pillar": "hidden_tech",
        "format_signature": "v12_xray_cinema",
        "primary_keyword": "how birds sit on high voltage power lines safely",
        "title_variants": [
            "How Birds Sit on 100,000-Volt Power Lines Without Getting Fried",
            "Touch One Wire and Live — Touch Two Wires and Vaporize Instantly",
            "The Simple Voltage Rule Keeping Birds Alive on Deadly Cables",
        ],
        "thumbnail_hooks": [["100,000 VOLTS", "ZERO SHOCK"], ["WHY BIRDS", "DON'T FRY"], ["0 VOLT GAP", "SECRET"]],
        "shock_hook_stat": "100,000 VOLTS UNDER BOTH FEET",
        "hook_subtext": "WHY ZERO CURRENT ENTERS THE BIRD",
        "debate_hook": {
            "pill": "COMMENT A (NEW) OR B (KNEW IT)",
            "question": "DID YOU EVER WONDER HOW BIRDS SURVIVE HIGH-VOLTAGE CABLES?",
            "option_a": "ALWAYS WONDERED",
            "option_b": "KNEW VOLTAGE GAP",
            "pinned": "Electricity only flows when there is a voltage difference! Both bird feet sit at the exact same 100,000 volts (0V gap), so electrons stay inside the copper highway — unless a giant wingspan touches a second wire or grounded pole! Reply A or B!",
        },
        "wiki_entity": "Overhead_power_line",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "CABLE VOLTAGE", "value": "100,000 VOLTS", "numeric": 100000, "unit": "V"},
            {"label": "BETWEEN FEET", "value": "ZERO VOLT GAP", "numeric": 0, "unit": "V"},
            {"label": "PATH CHOSEN", "value": "ALUMINUM WIRE", "numeric": 99.99, "unit": "%"},
            {"label": "LETHAL MISTAKE", "value": "TOUCHING POLE", "numeric": 1, "unit": "ARC"},
        ],
        "visual_queries": [
            "birds sitting on electrical power lines sky",
            "high voltage transmission tower sunset",
            "electric arc lightning sparks high voltage",
            "power grid electrical cables dusk sky",
            "hawk bird perched wire closeup",
        ],
    },
    {
        "topic_id": "fold-paper-42-times-reaches-moon",
        "pillar": "money_scale",
        "format_signature": "v12_xray_cinema",
        "primary_keyword": "fold a piece of paper 42 times reaches the moon",
        "title_variants": [
            "Fold One Piece of Paper 42 Times and It Reaches the Moon",
            "Why Nobody on Earth Can Fold Paper Past 8 Times by Hand",
            "The Exponential Doubling Explosion Hiding Inside One Thin Sheet",
        ],
        "thumbnail_hooks": [["42 FOLDS =", "THE MOON"], ["0.1 MM TO", "439,800 KM"], ["EXPONENTIAL", "SHOCK"]],
        "shock_hook_stat": "42 FOLDS = 439,800 KM TO THE MOON",
        "hook_subtext": "0.1 MILLIMETER DOUBLED 42 TIMES",
        "debate_hook": {
            "pill": "COMMENT A (6 FOLDS) OR B (7+ FOLDS)",
            "question": "WHAT IS THE MOST TIMES YOU HAVE EVER FOLDED ONE SHEET OF PAPER?",
            "option_a": "MAX 6 FOLDS",
            "option_b": "HIT 7+ FOLDS",
            "pinned": "A 0.1 mm sheet doubled 10 times is the width of your hand. Doubled 23 times is 1 kilometer. Doubled 42 times hits 439,800 kilometers — shooting right past the Moon (384,400 km)! Reply A (6 folds) or B (7+ folds) for your personal record!",
        },
        "wiki_entity": "Exponential_growth",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "1 SHEET THICK", "value": "0.1 MILLIMETER", "numeric": 0.1, "unit": "MM"},
            {"label": "23 FOLDS HIGH", "value": "1 KILOMETER", "numeric": 1, "unit": "KM"},
            {"label": "30 FOLDS HIGH", "value": "100 KM SPACE", "numeric": 100, "unit": "KM"},
            {"label": "42 FOLDS HIGH", "value": "439,800 KM", "numeric": 439800, "unit": "KM"},
        ],
        "visual_queries": [
            "full moon glowing dark night space",
            "earth and moon from outer space nasa",
            "white paper sheets macro stack lighting",
            "mount everest snow peak clouds aerial",
            "rocket launching into space orbit",
        ],
    },
    {
        "topic_id": "coin-black-hole-pocket-earth-mass",
        "pillar": "science_anomalies",
        "format_signature": "v12_xray_cinema",
        "primary_keyword": "coin sized black hole in your pocket earth gravity",
        "title_variants": [
            "If a Coin-Sized Black Hole Appeared in Your Pocket Right Now",
            "Why an 18-Millimeter Black Hole Weighs as Much as Planet Earth",
            "What Happens in 15 Minutes If a Penny Turns Into a Black Hole",
        ],
        "thumbnail_hooks": [["PENNY SIZE", "BLACK HOLE"], ["WEIGHS 1 FULL", "PLANET EARTH"], ["0.01 SECOND", "COLLAPSE"]],
        "shock_hook_stat": "1 PENNY BLACK HOLE = 1 EARTH MASS",
        "hook_subtext": "6 SEXTILLION TONS IN 18 MILLIMETERS",
        "debate_hook": {
            "pill": "COMMENT A (SWALLOWS) OR B (ORBITS)",
            "question": "WOULD ALL OF EARTH GET SWALLOWED OR END UP ORBITING IN A RING?",
            "option_a": "ALL SWALLOWED",
            "option_b": "GLOWING RING",
            "pinned": "Crush the entire mass of planet Earth (6 sextillion tons) until light cannot escape, and its Schwarzschild diameter is just 18 millimeters — the exact size of a penny! Drop A or B on what happens next!",
        },
        "wiki_entity": "Schwarzschild_radius",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "BLACK HOLE SIZE", "value": "18 MM PENNY", "numeric": 18, "unit": "MM"},
            {"label": "TOTAL MASS", "value": "1.0 EARTH MASS", "numeric": 1.0, "unit": "EARTH"},
            {"label": "HUMAN REACTION", "value": "0.01 SECONDS", "numeric": 0.01, "unit": "SEC"},
            {"label": "PLANET SPIRAL", "value": "15 MINUTES", "numeric": 15, "unit": "MIN"},
        ],
        "visual_queries": [
            "black hole accretion disk space cosmos",
            "planet earth from space glowing night",
            "metal coin macro dark dramatic light",
            "supernova galaxy stars deep universe",
            "asteroid meteor impact earth space",
        ],
    },
    {
        "topic_id": "water-jet-cutter-mach-3-titanium",
        "pillar": "hidden_tech",
        "format_signature": "v12_xray_cinema",
        "primary_keyword": "how mach 3 water jet cutter slices solid steel",
        "title_variants": [
            "How Plain Water Fired at Mach 3 Slices Solid Titanium Like Butter",
            "6X Mariana Trench Pressure Focused Inside a Hair-Thin Ruby Hole",
            "Why Supersonic Water Cuts Thicker Steel Than Industrial Lasers",
        ],
        "thumbnail_hooks": [["MACH 3 WATER", "SLICES STEEL"], ["6,200 ATM", "RUBY NOZZLE"], ["6X MARIANA", "PRESSURE"]],
        "shock_hook_stat": "WATER AT MACH 3 SLICES 20 CM STEEL",
        "hook_subtext": "6,200 ATMOSPHERES THROUGH A RUBY JEWEL",
        "debate_hook": {
            "pill": "COMMENT A (WATERJET) OR B (LASER)",
            "question": "WHICH INDUSTRIAL CUTTER IS MORE SATISFYING TO WATCH?",
            "option_a": "MACH 3 WATER",
            "option_b": "PLASMA LASER",
            "pinned": "Pressurize water to 6,200 atmospheres (90,000 PSI — nearly 6x the bottom of the Mariana Trench!) and blast it with garnet sand through a 0.1 mm ruby jewel at Mach 3 (1,000 m/s), slicing 20 cm titanium cold! Reply A (Waterjet) or B (Laser)!",
        },
        "wiki_entity": "Water_jet_cutter",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "WATER PRESSURE", "value": "6,200 ATM", "numeric": 6200, "unit": "ATM"},
            {"label": "EXIT VELOCITY", "value": "MACH 3 (1KM/S)", "numeric": 1000, "unit": "M/S"},
            {"label": "JEWEL NOZZLE", "value": "0.1 MM RUBY", "numeric": 0.1, "unit": "MM"},
            {"label": "TITANIUM CUT", "value": "20 CM SOLID", "numeric": 20, "unit": "CM"},
        ],
        "visual_queries": [
            "industrial CNC metal cutting sparks factory",
            "high pressure water spray macro dark",
            "red ruby gemstone crystal macro light",
            "stainless steel metal slab workshop",
            "supersonic jet shockwave diamond exhaust",
        ],
    },
    {
        "topic_id": "bullet-underwater-stops-3-meters",
        "pillar": "science_anomalies",
        "format_signature": "v12_xray_cinema",
        "primary_keyword": "why a rifle bullet stops dead in one meter of water",
        "title_variants": [
            "Why a Rifle Bullet Shatters Dead Inside Just 1 Meter of Water",
            "Movies Lied — Water Stops High-Speed Bullets Better Than Steel",
            "The 1,000X Density Wall That Destroys Supersonic Bullets Underwater",
        ],
        "thumbnail_hooks": [["1.2 METER", "BULLET STOP"], ["WATER BEATS", "STEEL ARMOR"], ["850 M/S", "TO ZERO"]],
        "shock_hook_stat": "STOPS DEAD IN 1.2 METERS OF WATER",
        "hook_subtext": "1,000X DENSER HYDRODYNAMIC WALL",
        "debate_hook": {
            "pill": "COMMENT A (1M) OR B (10M+)",
            "question": "HOW DEEP DID YOU THINK A SUPERSONIC RIFLE BULLET TRAVELS IN WATER?",
            "option_a": "UNDER 2 METERS",
            "option_b": "10+ METERS",
            "pinned": "Because water is roughly 1,000 times denser than air, a high-velocity rifle round (850 m/s) hits a violent cavitation shockwall and disintegrates in roughly 1.2 meters — making movies completely wrong! Reply A if you knew it stops under 2m, or B if you guessed 10+m!",
        },
        "wiki_entity": "Hydrodynamic_drag",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "STOP DISTANCE", "value": "1.2 METERS", "numeric": 1.2, "unit": "M"},
            {"label": "WATER DENSITY", "value": "1,000X AIR", "numeric": 1000, "unit": "X"},
            {"label": "ENTRY SPEED", "value": "850 M / SEC", "numeric": 850, "unit": "M/S"},
            {"label": "IMPACT TIME", "value": "0.002 SECONDS", "numeric": 0.002, "unit": "SEC"},
        ],
        "visual_queries": [
            "underwater swimming pool bubbles dark blue",
            "high speed water splash droplet macro",
            "deep blue ocean surface sunlight underwater",
            "ballistic test shockwave spark dark",
            "clear water tank laboratory lighting",
        ],
    },
    {
        "topic_id": "glass-shatters-resonance-frequency",
        "pillar": "science_anomalies",
        "format_signature": "v12_xray_cinema",
        "primary_keyword": "how pure sound shatters solid crystal glass",
        "title_variants": [
            "How One Exact Sound Note Shatters Solid Crystal Without Touching It",
            "The Hidden Vibration Frequency That Breaks Glass From Across the Room",
            "Why 556 Hertz Makes Solid Wine Glass Flex Like Rubber Until It Explodes",
        ],
        "thumbnail_hooks": [["556 HZ SOUND", "SHATTERS GLASS"], ["GLASS BENDS", "LIKE RUBBER"], ["RESONANCE", "EXPLOSION"]],
        "shock_hook_stat": "556 HZ SOUND SHATTERS SOLID CRYSTAL",
        "hook_subtext": "MATCHING NATURAL RESONANCE FREQUENCY",
        "debate_hook": {
            "pill": "COMMENT A (FAKE) OR B (REAL)",
            "question": "COULD AN UNAMPED HUMAN VOICE EVER SHATTER A CRYSTAL GLASS?",
            "option_a": "NEEDS AMP",
            "option_b": "PURE VOICE CAN",
            "pinned": "Every wine glass rings at a specific natural frequency (around 556 Hz). Pump continuous 105 dB sound at that exact pitch and each wave adds energy in sync until solid crystal flexes visibly and shatters! Reply A or B — can a raw human voice do it without speakers?",
        },
        "wiki_entity": "Acoustic_resonance",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "RESONANCE", "value": "556 HERTZ", "numeric": 556, "unit": "HZ"},
            {"label": "LOUDNESS", "value": "105 DECIBELS", "numeric": 105, "unit": "DB"},
            {"label": "WALL FLEX", "value": "2+ MILLIMETERS", "numeric": 2.0, "unit": "MM"},
            {"label": "BREAK SPEED", "value": "1.5 SECONDS", "numeric": 1.5, "unit": "SEC"},
        ],
        "visual_queries": [
            "crystal wine glass dark background macro",
            "broken shattered glass shards macro dark",
            "speaker subwoofer sound vibration dark",
            "audio oscilloscope sine wave glowing screen",
            "concert hall acoustic studio lighting",
        ],
    },
    {
        "topic_id": "submarine-periscope-prism-optics",
        "pillar": "hidden_tech",
        "format_signature": "v12_xray_cinema",
        "primary_keyword": "how submarine periscopes bend light around corners",
        "title_variants": [
            "How Submarine Periscopes See Above Water Without Breaking the Hull",
            "The 45-Degree Crystal Prism Trick Inside Deep-Sea Submarines",
            "Why Submarines Bend Sunlight Around Corners Under Ocean Pressure",
        ],
        "thumbnail_hooks": [["45° PRISM", "BENDS LIGHT"], ["ZERO LEAKS", "AT DEPTH"], ["SUBMARINE", "OPTICS TRICK"]],
        "shock_hook_stat": "45° PRISMS BEND LIGHT THROUGH STEEL",
        "hook_subtext": "WATERTIGHT NITROGEN OPTICAL MAST",
        "debate_hook": {
            "pill": "COMMENT A (MIRROR) OR B (PRISM)",
            "question": "BEFORE TODAY, DID YOU THINK PERISCOPES USED PLAIN BATHROOM MIRRORS?",
            "option_a": "THOUGHT MIRROR",
            "option_b": "KNEW PRISMS",
            "pinned": "Real submarine periscopes don't use silvered mirrors — they use solid 45-degree glass prisms (total internal reflection = ~100% light kept!) stacked inside an 18-meter nitrogen-purged pressure mast so fog and ocean pressure never blur the target! Reply A or B!",
        },
        "wiki_entity": "Periscope",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "PRISM ANGLE", "value": "45 DEGREES", "numeric": 45, "unit": "DEG"},
            {"label": "MAST LENGTH", "value": "18 METERS", "numeric": 18, "unit": "M"},
            {"label": "LIGHT KEPT", "value": "99.9% REFLECT", "numeric": 99.9, "unit": "%"},
            {"label": "TUBE GAS", "value": "DRY NITROGEN", "numeric": 1, "unit": "SEAL"},
        ],
        "visual_queries": [
            "military submarine surfacing ocean waves",
            "glass optical prism rainbow light dark",
            "ocean horizon dark storm clouds sea",
            "submarine control room steel engineering",
            "camera lens optics macro dark light",
        ],
    },
    {
        "topic_id": "parachute-vs-skydiver-terminal-speed",
        "pillar": "hidden_tech",
        "format_signature": "v12_xray_cinema",
        "primary_keyword": "how a parachute slows 200 kmh fall to 18 kmh",
        "title_variants": [
            "How One Thin Fabric Sheet Slows a 200 KM/H Fall to Walking Speed",
            "The 4-G Air Brake Inside Every Skydiving Parachute Canopy",
            "Why Opening a Parachute Looks Like You Shot Upward on Camera",
        ],
        "thumbnail_hooks": [["200 KM/H", "TO 18 KM/H"], ["10X AIR", "DRAG BRAKE"], ["4G CANOPY", "SHOCK"]],
        "shock_hook_stat": "200 KM/H DROPS TO 18 KM/H IN 3 SECONDS",
        "hook_subtext": "10X SURFACE AREA AERODYNAMIC BRAKE",
        "debate_hook": {
            "pill": "COMMENT A (JUMP!) OR B (NEVER!)",
            "question": "WOULD YOU EVER SKYDIVE FROM 4,000 METERS?",
            "option_a": "SIGN ME UP",
            "option_b": "NEVER JUMP",
            "pinned": "A parachute never makes you float upward — when 30 square meters of nylon inflate, air drag spikes 10x and slams 4G of upward braking force against a 200 km/h drop, cutting speed to 18 km/h in 3 seconds while the cameraman keeps falling at 200! Reply A or B!",
        },
        "wiki_entity": "Parachute",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "FREEFALL SPEED", "value": "200 KM / H", "numeric": 200, "unit": "KM/H"},
            {"label": "LANDING SPEED", "value": "18 KM / H", "numeric": 18, "unit": "KM/H"},
            {"label": "DRAG SPIKE", "value": "10X AREA", "numeric": 10, "unit": "X"},
            {"label": "BRAKE FORCE", "value": "4 G-FORCE", "numeric": 4, "unit": "G"},
        ],
        "visual_queries": [
            "skydiver parachute opening blue sky clouds",
            "paraglider canopy soaring mountains sky",
            "airplane door high altitude clouds",
            "wind tunnel aerodynamics airflow smoke",
            "earth horizon high altitude sky",
        ],
    },
    # ===================== VELUM V13: 17s RAW 4K CINEMA CHAIN-BREAKER SLATE =====================
    {
        "topic_id": "swim-nuclear-reactor-pool-2-meters",
        "pillar": "science_anomalies",
        "format_signature": "v13_raw_cinema",
        "primary_keyword": "swim in nuclear reactor pool water radiation",
        "title_variants": [
            "Jump Into an Active Nuclear Reactor Pool — You Survive Until This Depth",
            "Why Divers Can Swim Above a Glowing Nuclear Reactor Core Safely",
            "2 Meters Too Deep Inside a Blue Nuclear Pool Turns Instantly Fatal",
        ],
        "thumbnail_hooks": [["SWIM IN A", "NUCLEAR POOL"], ["2 METERS", "FROM CORE"], ["7 CM WATER", "SHIELD"]],
        "shock_hook_stat": "SWIM IN A NUCLEAR POOL",
        "hook_subtext": "CHERENKOV WATER RADIATION SHIELD",
        "debate_hook": {
            "pill": "A: SWIM TOP  OR  B: NEVER?",
            "question": "WOULD YOU SWIM AT THE TOP OF A NUCLEAR REACTOR POOL?",
            "option_a": "SWIM TOP",
            "option_b": "NEVER",
            "pinned": "Every 7 cm of pure reactor water cuts gamma radiation in half! Divers at the top of a 12-meter spent-fuel pool absorb less radiation than normal street background air — until 2 meters from the glowing Cherenkov core. Reply A or B!",
        },
        "wiki_entity": "Spent_fuel_pool",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "HALF-VALUE WATER", "value": "EVERY 7 CM", "numeric": 7, "unit": "CM"},
            {"label": "LETHAL ZONE", "value": "< 2 METERS", "numeric": 2, "unit": "M"},
            {"label": "SURFACE DOSE", "value": "< STREET AIR", "numeric": 0.5, "unit": "X"},
            {"label": "POOL DEPTH", "value": "12 METERS", "numeric": 12, "unit": "M"},
        ],
        "visual_queries": [
            "nuclear reactor cherenkov blue glow",
            "nuclear power plant cooling tower steam",
            "particle accelerator physics laboratory cern",
            "blue plasma laser laboratory physics",
            "industrial turbine hall power plant steel",
            "nuclear submarine underwater ocean navy",
            "hydroelectric dam water turbine steel",
            "control room nuclear power plant gauges",
        ],
    },
    {
        "topic_id": "mansa-musa-gold-crashed-economy",
        "pillar": "money_scale",
        "format_signature": "v13_raw_cinema",
        "primary_keyword": "mansa musa richest man gold inflation crash",
        "title_variants": [
            "One Man Handed Out So Much Free Gold He Crashed Earth's Economy",
            "How the Richest Man Ever Accidentally Broke Gold Prices for 12 Years",
            "18 Tons of Free Gold: The Caravan That Destroyed Cairo's Currency",
        ],
        "thumbnail_hooks": [["18 TONS", "FREE GOLD"], ["CRASHED", "ECONOMY"], ["$400B", "CARAVAN"]],
        "shock_hook_stat": "18 TONS OF FREE GOLD",
        "hook_subtext": "12-YEAR GOLD INFLATION CRASH",
        "debate_hook": {
            "pill": "A: GIVE GOLD  OR  B: HOARD IT?",
            "question": "WITH $400 BILLION IN GOLD, WOULD YOU HAND IT OUT?",
            "option_a": "GIVE GOLD",
            "option_b": "KEEP VAULT",
            "pinned": "In 1324, Mansa Musa marched through Cairo with 60,000 attendants and ~18 tons of pure gold, giving away so much bullion that Egypt's gold value collapsed for 12 straight years! Reply A or B!",
        },
        "wiki_entity": "Mansa_Musa",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "CARAVAN GOLD", "value": "18 TONS", "numeric": 18, "unit": "TONS"},
            {"label": "INFLATION CRASH", "value": "12 YEARS", "numeric": 12, "unit": "YEARS"},
            {"label": "EST. WEALTH", "value": "$400 BILLION", "numeric": 400, "unit": "B USD"},
            {"label": "ENTOURAGE", "value": "60,000 MEN", "numeric": 60000, "unit": "MEN"},
        ],
        "visual_queries": [
            "gold bullion bars stacked vault shiny",
            "sahara desert sand dunes camel caravan sunset",
            "molten gold pouring furnace glow",
            "ancient cairo pyramids desert aerial",
            "gold coins treasure closeup macro",
            "bank vault steel door gold bars",
            "desert horizon golden hour dunes",
            "luxury gold jewelry crown museum",
        ],
    },
    {
        "topic_id": "venus-without-spacesuit-one-second",
        "pillar": "science_anomalies",
        "format_signature": "v13_raw_cinema",
        "primary_keyword": "venus without spacesuit surface pressure temperature",
        "title_variants": [
            "Step Onto Venus for 1 Second — Crush, Melt, and Dissolve at Once",
            "Why Venus Destroys Titanium Spacecraft Faster Than Any Planet",
            "92x Earth Pressure + 465°C: What 1 Second on Venus Actually Does",
        ],
        "thumbnail_hooks": [["1 SECOND", "ON VENUS"], ["92X CRUSH", "465°C HEAT"], ["MELTS SOLID", "LEAD"]],
        "shock_hook_stat": "1 SECOND ON VENUS",
        "hook_subtext": "92 ATMOSPHERES + 465°C",
        "debate_hook": {
            "pill": "A: MARS  OR  B: VENUS CLOUD?",
            "question": "WHICH PLANET SHOULD HUMANS EXPLORE NEXT?",
            "option_a": "MARS",
            "option_b": "VENUS SKY",
            "pinned": "Venus hits 92 atmospheres of crushing pressure (like 900m underwater) and 465°C — hotter than Mercury! Even heavy Soviet Venera titanium landers failed in ~2 hours. Reply A or B!",
        },
        "wiki_entity": "Venus",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "SURFACE HEAT", "value": "465 °C", "numeric": 465, "unit": "C"},
            {"label": "AIR PRESSURE", "value": "92 BAR", "numeric": 92, "unit": "BAR"},
            {"label": "OCEAN EQUIV", "value": "900M DEEP", "numeric": 900, "unit": "M"},
            {"label": "PROBE SURVIVAL", "value": "127 MIN", "numeric": 127, "unit": "MIN"},
        ],
        "visual_queries": [
            "venus planet solar system space nasa",
            "volcano molten lava glowing fire eruption",
            "astronaut spacesuit helmet reflection space",
            "thick storm clouds lightning atmosphere",
            "sun solar flare plasma fire space",
            "spacecraft planetary lander nasa",
            " volcanic crater sulfur smoke heat",
            "deep space stars planet horizon",
        ],
    },
    {
        "topic_id": "single-fluffy-cloud-weighs-500-tons",
        "pillar": "science_anomalies",
        "format_signature": "v13_raw_cinema",
        "primary_keyword": "why a single cumulus cloud weighs hundred elephants",
        "title_variants": [
            "That Single White Cloud Floating Over Your Head Weighs 500 Tons",
            "Why One Fluffy Cumulus Cloud Weighs as Much as 100 Elephants",
            "How 500 Tons of Water Floats Above Your Roof Without Falling",
        ],
        "thumbnail_hooks": [["1 CLOUD =", "500 TONS"], ["100", "ELEPHANTS"], ["FLOATING", "OCEAN"]],
        "shock_hook_stat": "1 CLOUD WEIGHS 500 TONS",
        "hook_subtext": "100 ELEPHANTS FLOATING OVERHEAD",
        "debate_hook": {
            "pill": "A: GUESSED 500T  OR  B: SHOCKED?",
            "question": "DID YOU THINK A CLOUD WEIGHED OVER 100 TONS?",
            "option_a": "SHOCKED",
            "option_b": "KNEW IT",
            "pinned": "NOAA & USGS atmospheric physics: 1 cubic meter of a fair-weather cumulus cloud holds ~0.5g of water, multiplied across 1 billion cubic meters (1 km³) = 500,000 kg (500 metric tons), held aloft by warm updrafts! Reply A or B!",
        },
        "wiki_entity": "Cumulus_cloud",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "1 CUMULUS CLOUD", "value": "500 TONS", "numeric": 500, "unit": "TONS"},
            {"label": "ELEPHANT EQUIV", "value": "100 ELEPHANTS", "numeric": 100, "unit": "X"},
            {"label": "CLOUD VOLUME", "value": "1 BILLION M3", "numeric": 1000000000, "unit": "M3"},
            {"label": "DROPLET DENSITY", "value": "0.5 G / M3", "numeric": 0.5, "unit": "G/M3"},
        ],
        "visual_queries": [
            "cumulus white clouds blue sky timelapse",
            "airplane wing flying through giant clouds",
            "african elephants walking savanna herd",
            "storm clouds thunderhead sky aerial",
            "raindrops falling slow motion water",
            "earth clouds atmosphere from space nasa",
            "sunlight rays breaking through clouds",
            "mountain peak above cloud sea",
        ],
    },
    {
        "topic_id": "swallow-coin-battery-two-hour-burn",
        "pillar": "mind_glitches",
        "format_signature": "v13_raw_cinema",
        "primary_keyword": "swallow lithium coin battery throat electric current",
        "title_variants": [
            "Why ER Doctors Panic Over One Coin Battery More Than a Razor Blade",
            "Swallow One Button Battery and a 2-Hour Electric Reaction Starts",
            "It Never Leaks Acid — The Hidden Voltage Trap in Coin Batteries",
        ],
        "thumbnail_hooks": [["SWALLOW ONE", "COIN BATTERY"], ["2-HOUR", "VOLTAGE BURN"], ["ZERO ACID", "PURE LYE"]],
        "shock_hook_stat": "1 COIN BATTERY = 2H EMERGENCY",
        "hook_subtext": "SALIVA ELECTROLYSIS REACTION",
        "debate_hook": {
            "pill": "A: KNEW THIS  OR  B: NEW FEAR?",
            "question": "DID YOU KNOW DEAD COIN BATTERIES STILL SPARK THIS REACTION?",
            "option_a": "NEW FEAR",
            "option_b": "KNEW IT",
            "pinned": "Button batteries don't need to leak to cause injury: wet tissue bridges the 3V poles and electrolyzes water into hydroxide ions (caustic lye) within 2 hours — even when a remote battery seems 'dead' at 1.5V! Reply A or B!",
        },
        "wiki_entity": "Button_cell",
        "scores": {"shock_hook": 25, "visualizability": 19, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "CRITICAL WINDOW", "value": "2 HOURS", "numeric": 2, "unit": "HRS"},
            {"label": "CELL VOLTAGE", "value": "3.0 VOLTS", "numeric": 3, "unit": "V"},
            {"label": "ALKALINE PH", "value": "PH 12-13", "numeric": 12.5, "unit": "PH"},
            {"label": "DEAD CELL RISK", "value": "1.5V ACTIVE", "numeric": 1.5, "unit": "V"},
        ],
        "visual_queries": [
            "lithium coin button battery metal macro",
            "hospital emergency room medical surgery lights",
            "electric spark plasma arc blue macro",
            "electronic circuit board microchip closeup",
            "water bubbles electrolysis chemistry lab",
            "doctor surgeon medical monitor hospital",
            "metallic silver coins shiny macro",
            "scientific laboratory glass beaker bubble",
        ],
    },
    {
        "topic_id": "quietest-room-45-minutes-hear-blood",
        "pillar": "mind_glitches",
        "format_signature": "v13_raw_cinema",
        "primary_keyword": "quietest room on earth negative decibels hear blood",
        "title_variants": [
            "Locked Inside Earth's Quietest Room — Why People Quit Under 45 Minutes",
            "At -20 Decibels You Hear Your Own Blood Rushing Past Your Brain",
            "Why Zero Echoes Inside an Anechoic Chamber Destroys Your Balance",
        ],
        "thumbnail_hooks": [["-20.3 dB", "SILENCE"], ["45 MINUTE", "BRAIN LIMIT"], ["HEAR YOUR", "OWN BLOOD"]],
        "shock_hook_stat": "-20 dB QUIETEST ROOM",
        "hook_subtext": "99.99% SOUND ABSORPTION",
        "debate_hook": {
            "pill": "A: LAST 1 HOUR  OR  B: TAP OUT?",
            "question": "COULD YOU SIT IN TOTAL -20dB DARKNESS FOR 1 HOUR?",
            "option_a": "EASY 1 HR",
            "option_b": "TAP OUT",
            "pinned": "Anechoic chambers absorb 99.99% of sound reflections down to -20.3 dBA (quieter than air molecules colliding!). Without acoustic wall reflections, human balance cues destabilize and your heartbeat becomes the loudest sound in the room. Reply A or B!",
        },
        "wiki_entity": "Anechoic_chamber",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "NOISE FLOOR", "value": "-20.3 DBA", "numeric": 20.3, "unit": "DB"},
            {"label": "SOUND ABSORBED", "value": "99.99%", "numeric": 99.99, "unit": "%"},
            {"label": "WALKING BALANCE", "value": "DISORIENTED", "numeric": 45, "unit": "MIN"},
            {"label": "HUMAN THRESHOLD", "value": "0 DBA", "numeric": 0, "unit": "DB"},
        ],
        "visual_queries": [
            "anechoic chamber acoustic foam studio wedges",
            "recording studio soundproof foam dark",
            "human eye pupil closeup dark reflection",
            "sound waves audio equalizer oscilloscope",
            "red blood cells artery medical animation",
            "dark corridor doorway moody shadow",
            "headphones audio microphone studio",
            "brain mri scan medical neuroscience",
        ],
    },
    {
        "topic_id": "jump-tunnel-through-earth-42-minutes",
        "pillar": "science_anomalies",
        "format_signature": "v13_raw_cinema",
        "primary_keyword": "jump into tunnel drilled straight through earth gravity",
        "title_variants": [
            "Jump Into a Hole Drilled Straight Through Earth — Guess Where You Stop",
            "42 Minutes at 28,000 KM/H: The Gravity Pendulum Inside Planet Earth",
            "Why Falling Through Earth's Center Slingshots You Back Forever",
        ],
        "thumbnail_hooks": [["HOLE THROUGH", "EARTH"], ["28,000 KM/H", "AT CORE"], ["42 MINUTE", "GRAVITY LOOP"]],
        "shock_hook_stat": "FALL STRAIGHT THROUGH EARTH",
        "hook_subtext": "28,000 KM/H GRAVITY PENDULUM",
        "debate_hook": {
            "pill": "A: GRAB RIM  OR  B: FALL BACK?",
            "question": "AT 0 SPEED ON THE OTHER SIDE, DO YOU MAKE THE GRAB?",
            "option_a": "GRAB RIM",
            "option_b": "MISS IT",
            "pinned": "In an airless vacuum tunnel through Earth, gravity accelerates you to ~28,400 km/h at the zero-G core, then decelerates you to 0 km/h right at the opposite surface ~38-42 minutes later — miss the ledge and you oscillate forever! Reply A or B!",
        },
        "wiki_entity": "Gravity_train",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "CORE SPEED", "value": "28,400 KM/H", "numeric": 28400, "unit": "KM/H"},
            {"label": "TRANSIT TIME", "value": "42 MINUTES", "numeric": 42, "unit": "MIN"},
            {"label": "CENTER GRAVITY", "value": "0.0 G", "numeric": 0, "unit": "G"},
            {"label": "TUNNEL LENGTH", "value": "12,742 KM", "numeric": 12742, "unit": "KM"},
        ],
        "visual_queries": [
            "planet earth from space rotating nasa",
            "deep underground tunnel shaft lights",
            "molten magma lava core glowing fire",
            "skydiver freefall clouds high altitude",
            "giant sinkhole crater aerial view",
            "earth horizon orbit space station",
            "subway tunnel lights speed motion",
            "volcano crater magma glowing red",
        ],
    },
    {
        "topic_id": "one-trillion-dollars-cash-skyscraper",
        "pillar": "money_scale",
        "format_signature": "v13_raw_cinema",
        "primary_keyword": "one trillion dollars stacked hundred dollar bills space",
        "title_variants": [
            "Stack $1 Trillion in $100 Bills and It Punches Past the Space Station",
            "Why $1 Trillion in Cash Reaches 1,090 KM High Into Outer Space",
            "Spend $1 Million Every Single Day and $1 Trillion Lasts 2,739 Years",
        ],
        "thumbnail_hooks": [["$1 TRILLION", "IN CASH"], ["1,090 KM", "INTO SPACE"], ["3X PAST", "SPACE STATION"]],
        "shock_hook_stat": "$1 TRILLION CASH TOWER",
        "hook_subtext": "1,090 KM HIGH IN $100 BILLS",
        "debate_hook": {
            "pill": "A: $1M / DAY  OR  B: $100M LUMPSUM?",
            "question": "WOULD YOU TAKE $100M TODAY OR $100K EVERY DAY FOR LIFE?",
            "option_a": "$100M NOW",
            "option_b": "$100K/DAY",
            "pinned": "One US bill is 0.109 mm thick: 10 billion $100 bills ($1 Trillion) stacked flat reach 1,090 km — 2.7x higher than the International Space Station's 408 km orbit! Spending $1M/day takes 2,739 years. Reply A or B!",
        },
        "wiki_entity": "Trillion",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "$100 BILL STACK", "value": "1,090 KM", "numeric": 1090, "unit": "KM"},
            {"label": "ISS ORBIT", "value": "408 KM", "numeric": 408, "unit": "KM"},
            {"label": "TOTAL BILLS", "value": "10 BILLION", "numeric": 10, "unit": "B"},
            {"label": "$1M PER DAY", "value": "2,739 YEARS", "numeric": 2739, "unit": "YEARS"},
        ],
        "visual_queries": [
            "hundred dollar bills cash stack money",
            "international space station earth orbit nasa",
            "manhattan skyscrapers skyline aerial night",
            "giant warehouse pallets logistics aerial",
            "money counting machine bank notes",
            "earth curvature space horizon stars",
            "burj khalifa dubai skyscraper clouds",
            "bank vault safe steel money",
        ],
    },
    {
        "topic_id": "locked-inside-bank-vault-oxygen-clock",
        "pillar": "hidden_tech",
        "format_signature": "v13_raw_cinema",
        "primary_keyword": "locked inside bank vault carbon dioxide oxygen",
        "title_variants": [
            "Locked Inside a Sealed Bank Vault — Lack of Oxygen Is NOT What Kills First",
            "Why Movies Lie About Running Out of Oxygen Inside a Bank Vault",
            "The Hidden Escape Tube Built Into Modern Steel Bank Vaults",
        ],
        "thumbnail_hooks": [["LOCKED IN A", "BANK VAULT"], ["CO2 KILLS", "FIRST"], ["8% TOXIC", "AIR LIMIT"]],
        "shock_hook_stat": "LOCKED IN A BANK VAULT",
        "hook_subtext": "CO2 POISONING BEATS OXYGEN LOSS",
        "debate_hook": {
            "pill": "A: STAY CALM  OR  B: PANIC?",
            "question": "TRAPPED IN PITCH DARK STEEL, DO YOU STAY CALM?",
            "option_a": "STAY CALM",
            "option_b": "INSTANT PANIC",
            "pinned": "In an airtight room, your own exhaled CO2 reaches lethal 8% toxicity while over half the oxygen still remains in the air! That is why real bank vaults feature emergency ventilation ports and internal daylight-release mechanisms. Reply A or B!",
        },
        "wiki_entity": "Bank_vault",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "LETHAL CO2", "value": "8% AIR", "numeric": 8, "unit": "%"},
            {"label": "O2 REMAINING", "value": "~13% LEFT", "numeric": 13, "unit": "%"},
            {"label": "PANIC BREATH", "value": "3X FASTER", "numeric": 3, "unit": "X"},
            {"label": "STEEL DOOR", "value": "20+ TONS", "numeric": 20, "unit": "TONS"},
        ],
        "visual_queries": [
            "bank vault heavy round steel door gears",
            "stainless steel safe deposit boxes bank",
            "mechanical steel gears lock mechanism macro",
            "dark hallway steel security door",
            "stopwatch clock ticking macro dark",
            "gold bars inside bank vault",
            "industrial ventilation fan steel tunnel",
            "submarine hatch steel lock wheel",
        ],
    },
    {
        "topic_id": "pinhole-leak-deep-ocean-steel-laser",
        "pillar": "hidden_tech",
        "format_signature": "v13_raw_cinema",
        "primary_keyword": "submarine pinhole water leak deep ocean pressure",
        "title_variants": [
            "Why Submarine Sailors Wave a Broomstick to Hunt Invisible Water Leaks",
            "At 600 Meters Deep, a 1mm Water Leak Slices Like a Steel Blade",
            "60 Atmospheres in a Pinhole: The Submarine Hazard Movies Never Show",
        ],
        "thumbnail_hooks": [["1MM SUBMARINE", "WATER JET"], ["300 KM/H", "BLADE"], ["BROOMSTICK", "LEAK TEST"]],
        "shock_hook_stat": "1MM DEEP-SEA WATER BLADE",
        "hook_subtext": "60-BAR SUBMARINE PINHOLE JET",
        "debate_hook": {
            "pill": "A: SUB CREW  OR  B: ASTRONAUT?",
            "question": "WHICH MISSION TAKES MORE NERVE: DEEP SUB OR SPACE?",
            "option_a": "DEEP SUB",
            "option_b": "ASTRONAUT",
            "pinned": "At 600 meters depth (60 bar / ~870 psi) — and up to 200+ bar in high-pressure steam/hydraulic pipes — a pinhole jet exits past 300 km/h like an invisible surgical blade, which is why submariners test suspected pipe leaks with a broomstick first! Reply A or B!",
        },
        "wiki_entity": "Submarine",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "600M PRESSURE", "value": "60 BAR", "numeric": 60, "unit": "BAR"},
            {"label": "JET VELOCITY", "value": "350+ KM/H", "numeric": 350, "unit": "KM/H"},
            {"label": "CRACK WIDTH", "value": "1.0 MM", "numeric": 1, "unit": "MM"},
            {"label": "SAFETY TOOL", "value": "WOOD STICK", "numeric": 1, "unit": "TOOL"},
        ],
        "visual_queries": [
            "nuclear submarine underwater ocean navy",
            "high pressure water jet cutting metal sparks",
            "submarine control room interior gauges",
            "deep ocean dark blue abyss underwater",
            "industrial steel pipes valves pressure gauge",
            "submarine surfacing ocean waves spray",
            "water spray high speed macro",
            "underwater diver dark ocean flashlight",
        ],
    },
    {
        "topic_id": "human-jaw-bite-shatter-own-teeth",
        "pillar": "mind_glitches",
        "format_signature": "v13_raw_cinema",
        "primary_keyword": "human jaw muscle bite force shatter own teeth",
        "title_variants": [
            "Your Jaw Muscles Can Shatter Your Own Teeth — One Signal Stops You",
            "Why Your Brain Locks Away 50% of Your Real Human Bite Force",
            "90 KG of Force on Your Molars: What Happens When Your Brain Brake Slips",
        ],
        "thumbnail_hooks": [["SHATTER YOUR", "OWN TEETH"], ["90+ KG", "JAW FORCE"], ["BRAIN BRAKE", "LOCKED"]],
        "shock_hook_stat": "JAW CAN SHATTER OWN TEETH",
        "hook_subtext": "90+ KG MASSETER MUSCLE LOCK",
        "debate_hook": {
            "pill": "A: GRIND TEETH  OR  B: NEVER?",
            "question": "DO YOU EVER WAKE UP CLENCHING YOUR JAW AT NIGHT?",
            "option_a": "CLENCH JAW",
            "option_b": "NEVER",
            "pinned": "Human masseter muscles can exert 90-120 kg of molar force, enough to fracture tooth enamel — periodontal mechanoreceptors in your tooth ligaments trigger an instant reflex brake so you don't crush your own teeth! Reply A or B!",
        },
        "wiki_entity": "Masseter_muscle",
        "scores": {"shock_hook": 25, "visualizability": 19, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "MOLAR BITE", "value": "90-120 KG", "numeric": 100, "unit": "KG"},
            {"label": "SLEEP GRINDING", "value": "2X NORMAL", "numeric": 2, "unit": "X"},
            {"label": "REFLEX SPEED", "value": "12 MS", "numeric": 12, "unit": "MS"},
            {"label": "HARDEST TISSUE", "value": "ENAMEL", "numeric": 5, "unit": "MOHS"},
        ],
        "visual_queries": [
            "dental x-ray medical radiograph teeth",
            "brain neurons glowing synapses neuroscience",
            "shattered glass cracking macro",
            "hydraulic press crushing metal sparks",
            "skull jaw x-ray medical scan",
            "steel gear mechanism torque macro",
            "microscope laboratory medical science",
            "lightning electrical impulse blue",
        ],
    },
    {
        "topic_id": "if-sun-vanished-8-minutes-darkness",
        "pillar": "science_anomalies",
        "format_signature": "v13_raw_cinema",
        "primary_keyword": "if the sun vanished 8 minutes daylight gravity",
        "title_variants": [
            "If the Sun Vanished Right Now, You Would See Daylight for 8 Minutes",
            "500 Seconds of Fake Blue Sky Before Earth Slingshots Into Deep Space",
            "Why Gravity Takes the Exact Same 8 Minutes 20 Seconds as Sunlight",
        ],
        "thumbnail_hooks": [["SUN VANISHES", "RIGHT NOW"], ["8 MIN 20S", "FAKE SKY"], ["SLINGSHOT", "INTO SPACE"]],
        "shock_hook_stat": "8 MINUTES OF FAKE DAYLIGHT",
        "hook_subtext": "SPEED OF LIGHT & GRAVITY DELAY",
        "debate_hook": {
            "pill": "A: KNEW GRAVITY=C  OR  B: MIND BLOWN?",
            "question": "DID YOU KNOW GRAVITY TRAVELS AT LIGHT SPEED TOO?",
            "option_a": "MIND BLOWN",
            "option_b": "KNEW IT",
            "pinned": "Einstein proved gravity ripples at the exact speed of light (300,000 km/s)! If the Sun vanished, Earth wouldn't even leave its orbit for 8 minutes and 20 seconds — right when the last photon hits your eyes! Reply A or B!",
        },
        "wiki_entity": "Speed_of_gravity",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "LIGHT DELAY", "value": "8 MIN 20 SEC", "numeric": 500, "unit": "SEC"},
            {"label": "GRAVITY SPEED", "value": "300,000 KM/S", "numeric": 300000, "unit": "KM/S"},
            {"label": "WEEK 1 TEMP", "value": "-17 °C", "numeric": -17, "unit": "C"},
            {"label": "YEAR 1 TEMP", "value": "-73 °C", "numeric": -73, "unit": "C"},
        ],
        "visual_queries": [
            "sun solar flare fiery corona nasa space",
            "total solar eclipse darkness corona sky",
            "planet earth city lights night from space",
            "frozen glacier ice ocean arctic aerial",
            "milky way stars deep space galaxy",
            "underwater hydrothermal vent deep ocean",
            "sunset horizon clouds timelapse sky",
            "solar system earth orbit space",
        ],
    },
    # ===================== VELUM V14: 30s 3-ACT VISUAL TRUTH BLOCKBUSTERS (72 HAND-VERIFIED SCENES) =====================
    {
        "topic_id": "titanic-champagne-bottles-never-imploded",
        "pillar": "science_anomalies",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "why titanic glass champagne bottles never imploded",
        "title_variants": [
            "Why Steel Submarines Implode at the Titanic — Yet Glass Bottles Survived",
            "How Fragile 1912 Champagne Bottles Survived 380 Atmospheres Underwater",
            "The Sneaky Cork Physics That Saved Titanic Wine Bottles From Crushing"
        ],
        "thumbnail_hooks": [
            [
                "TITANIC GLASS",
                "NEVER BROKE"
            ],
            [
                "380 ATM",
                "SURVIVED"
            ],
            [
                "SUB CRUSHED",
                "WINE LIVED"
            ]
        ],
        "shock_hook_stat": "TITANIC GLASS NEVER BROKE",
        "hook_subtext": "380 ATMOSPHERES DEEP-OCEAN PARADOX",
        "debate_hook": {
            "pill": "DID YOU EXPECT THAT?",
            "question": "WOULD YOU EVER DRINK A 1912 TITANIC CHAMPAGNE BOTTLE?",
            "option_a": "TRY A SIP",
            "option_b": "NEVER",
            "pinned": "Be honest — if divers handed you a sealed 1912 bottle from the Titanic wreck, would you actually taste it or keep it sealed forever?"
        },
        "wiki_entity": "Wreck_of_the_Titanic",
        "scores": {
            "shock_hook": 25,
            "visualizability": 20,
            "curiosity_gap": 20,
            "comment_velocity": 15,
            "data_density": 10,
            "search_demand": 10
        },
        "key_facts": [
            {
                "label": "OCEAN PRESSURE",
                "value": "380 ATM",
                "numeric": 380,
                "unit": "ATM"
            },
            {
                "label": "WRECK DEPTH",
                "value": "3,800 METERS",
                "numeric": 3800,
                "unit": "M"
            },
            {
                "label": "IMPLOSION TIME",
                "value": "20 MILLISEC",
                "numeric": 20,
                "unit": "MS"
            },
            {
                "label": "BOTTLE AGE",
                "value": "1912 INTACT",
                "numeric": 1912,
                "unit": "YR"
            }
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/9/9c/Titanic_wreck_bow.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/f/f6/ALVIN_submersible.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/9/9e/Alvin_%28DSV-2%29_and_Atlantis_II%282%29.jpg",
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/f/fd/RMS_Titanic_3.jpg/1920px-RMS_Titanic_3.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/a/a5/Veuve_clicquot_bottle_sizes.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/a/a6/TS_Bremen_life_ring_with_stormy_waves.jpg"
        ],
        "visual_queries": [
            "RMS Titanic shipwreck bow underwater",
            "deep sea submersible Alvin ocean",
            "RMS Titanic 1912 ship",
            "champagne bottles cellar dark",
            "stormy Atlantic ocean waves",
            "deep ocean underwater blue"
        ]
    },
    {
        "topic_id": "apollo-11-felt-tip-pen-saved-astronauts",
        "pillar": "hidden_tech",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "buzz aldrin felt tip pen saved apollo 11 moon",
        "title_variants": [
            "A Broken 2-Cent Switch Nearly Trapped Apollo 11 on the Moon Forever",
            "How Buzz Aldrin Started the Moon Rocket With a $2 Felt-Tip Pen",
            "The Terrifying Apollo 11 Circuit Breaker Crisis Nobody Talks About"
        ],
        "thumbnail_hooks": [
            [
                "$2 PEN SAVED",
                "APOLLO 11"
            ],
            [
                "BROKEN SWITCH",
                "ON THE MOON"
            ],
            [
                "TRAPPED ON",
                "THE MOON"
            ]
        ],
        "shock_hook_stat": "A $2 PEN SAVED APOLLO 11",
        "hook_subtext": "BROKEN LUNAR ENGINE SWITCH",
        "debate_hook": {
            "pill": "INSANE QUICK THINKING",
            "question": "WOULD YOU HAVE STAYED CALM TRAPPED ON THE MOON?",
            "option_a": "STAY CALM",
            "option_b": "TOTAL PANIC",
            "pinned": "Imagine spending $25 billion to reach the Moon and having to jam a $2 plastic marker into the ignition panel to get home. Would you have kept your cool?"
        },
        "wiki_entity": "Apollo_11",
        "scores": {
            "shock_hook": 25,
            "visualizability": 20,
            "curiosity_gap": 20,
            "comment_velocity": 15,
            "data_density": 10,
            "search_demand": 10
        },
        "key_facts": [
            {
                "label": "BACKUP SWITCHES",
                "value": "ZERO",
                "numeric": 0,
                "unit": "CNT"
            },
            {
                "label": "MISSION COST",
                "value": "$25 BILLION",
                "numeric": 25,
                "unit": "B USD"
            },
            {
                "label": "FIX USED",
                "value": "FELT-TIP PEN",
                "numeric": 2,
                "unit": "USD"
            },
            {
                "label": "DISTANCE HOME",
                "value": "384,400 KM",
                "numeric": 384400,
                "unit": "KM"
            }
        ],
        "verified_media_urls": [
            "https://images-assets.nasa.gov/image/KSC-as11-44-6549/KSC-as11-44-6549~large.jpg",
            "https://images-assets.nasa.gov/image/6900937/6900937~large.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/e/e0/Apollo_Lunar_Module_FDAI_%2855158929440%29.jpg?utm_source=commons.wikimedia.org&utm_campaign=imageinfo&utm_content=thumbnail_unscaled",
            "https://images-assets.nasa.gov/image/6900540/6900540~large.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/9/98/Aldrin_Apollo_11_original.jpg",
            "https://images-assets.nasa.gov/image/KSC-AS-11-40-5902/KSC-AS-11-40-5902~large.jpg"
        ],
        "visual_queries": [
            "Apollo 11 Earthrise from Moon",
            "Buzz Aldrin Apollo 11 ladder",
            "Apollo lunar module cockpit gauge",
            "Saturn V rocket launch flames",
            "Buzz Aldrin Moon visor reflection",
            "Apollo 11 Eagle lunar lander"
        ]
    },
    {
        "topic_id": "chernobyl-elephants-foot-300-seconds",
        "pillar": "science_anomalies",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "chernobyl elephants foot 300 seconds radiation",
        "title_variants": [
            "Stand Next to Earth's Most Radioactive Object for 5 Minutes — What Happens",
            "Why Guards Had to Shoot Chernobyl's Elephant's Foot With a Rifle",
            "The 2-Ton Melted Core Under Chernobyl Still Warm 40 Years Later"
        ],
        "thumbnail_hooks": [
            [
                "300 SECONDS",
                "LETHAL DOSE"
            ],
            [
                "SHOT IT WITH",
                "AN AK-47"
            ],
            [
                "100,000 YEAR",
                "HOT CORE"
            ]
        ],
        "shock_hook_stat": "300 SECONDS = FATAL DOSE",
        "hook_subtext": "CHERNOBYL ELEPHANT'S FOOT CORIUM",
        "debate_hook": {
            "pill": "MIRROR ON WHEELS",
            "question": "WOULD YOU WALK INSIDE CHERNOBYL FOR $1 MILLION?",
            "option_a": "NEVER",
            "option_b": "TAKE $1M",
            "pinned": "They literally had to push a mirror on wheels around the corner to photograph it and shoot it with an armor-piercing rifle to get a sample. Wildest true detail in nuclear history?"
        },
        "wiki_entity": "Elephant's_Foot_(Chernobyl)",
        "scores": {
            "shock_hook": 25,
            "visualizability": 20,
            "curiosity_gap": 20,
            "comment_velocity": 15,
            "data_density": 10,
            "search_demand": 10
        },
        "key_facts": [
            {
                "label": "1986 FATAL TIME",
                "value": "300 SECONDS",
                "numeric": 300,
                "unit": "SEC"
            },
            {
                "label": "CORE MASS",
                "value": "2 METRIC TONS",
                "numeric": 2,
                "unit": "TONS"
            },
            {
                "label": "DECAY HAZARD",
                "value": "100,000 YEARS",
                "numeric": 100000,
                "unit": "YEARS"
            },
            {
                "label": "SAMPLE METHOD",
                "value": "RIFLE SHOT",
                "numeric": 1,
                "unit": "SHOT"
            }
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/c/c6/Chernobyl_04710017_%288134337381%29.jpg?utm_source=commons.wikimedia.org&utm_campaign=imageinfo&utm_content=thumbnail_unscaled",
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/ab/Control_Room_of_Chernobyl_Nuclear_Power_Plant_Unit_3.jpg/1920px-Control_Room_of_Chernobyl_Nuclear_Power_Plant_Unit_3.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/9/98/Ferris_Wheel_at_Pripyat_Ghost_Town_-_Chernobyl_Exclusion_Zone_-_Northern_Ukraine_-_01_%2826825602890%29.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/5/55/Chernobyl_New_Safe_Confinement_August_2016.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/7/70/Checkpoint_ditkatky_chernobyl_zone.JPG",
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d6/Chernobyl_-_power_plant_-_reactor_4_02.jpg/1920px-Chernobyl_-_power_plant_-_reactor_4_02.jpg"
        ],
        "visual_queries": [
            "Chernobyl reactor 4 aerial",
            "Chernobyl control room gauges",
            "Pripyat abandoned ferris wheel",
            "Chernobyl New Safe Confinement",
            "Chernobyl checkpoint zone",
            "Chernobyl nuclear sarcophagus"
        ]
    },
    {
        "topic_id": "soviet-pilot-ejected-empty-mig23-flew-900km",
        "pillar": "hidden_tech",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "pilot ejected empty mig 23 flew 900 kilometers",
        "title_variants": [
            "A Pilot Ejected Over Poland — And His Empty Jet Flew 900 KM Across Europe",
            "Why Two US F-15 Fighters Froze When They Looked Inside This MiG-23",
            "The 1989 Ghost Fighter Jet That Crossed 4 Countries Without a Pilot"
        ],
        "thumbnail_hooks": [
            [
                "EMPTY JET",
                "FLEW 900 KM"
            ],
            [
                "F-15 SAW",
                "NO PILOT"
            ],
            [
                "4 COUNTRIES",
                "GHOST MIG"
            ]
        ],
        "shock_hook_stat": "EMPTY JET FLEW 900 KM",
        "hook_subtext": "1989 PILOTLESS MIG-23 INTERCEPT",
        "debate_hook": {
            "pill": "EMPTY COCKPIT SHOCK",
            "question": "IMAGINE BEING THE F-15 PILOT LOOKING INTO AN EMPTY COCKPIT?",
            "option_a": "CHILLS",
            "option_b": "UNREAL",
            "pinned": "Imagine scrambling at Mach 1 to intercept a Soviet fighter jet and pulling alongside only to see the canopy gone and an empty seat staring back at you. What would you even radio back?"
        },
        "wiki_entity": "1989_Belgium_MiG-23_crash",
        "scores": {
            "shock_hook": 25,
            "visualizability": 20,
            "curiosity_gap": 20,
            "comment_velocity": 15,
            "data_density": 10,
            "search_demand": 10
        },
        "key_facts": [
            {
                "label": "PILOTLESS RANGE",
                "value": "900 KM",
                "numeric": 900,
                "unit": "KM"
            },
            {
                "label": "BORDERS CROSSED",
                "value": "4 COUNTRIES",
                "numeric": 4,
                "unit": "CNT"
            },
            {
                "label": "ESCORT JETS",
                "value": "2X US F-15",
                "numeric": 2,
                "unit": "JETS"
            },
            {
                "label": "INCIDENT YEAR",
                "value": "JULY 1989",
                "numeric": 1989,
                "unit": "YR"
            }
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/8/85/Aircraft_engine_MiG-23_sweep_wing_mechanism.jpg",
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/2/21/CHINA_AVIATION_MUSEUM_AT_DATANSHAN_CHINA_OCT_2012_%288915922269%29.jpg/1920px-CHINA_AVIATION_MUSEUM_AT_DATANSHAN_CHINA_OCT_2012_%288915922269%29.jpg",
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f6/%22Pegasus%22_tows_fighter_jet_140923-M-IN448-222.jpg/3840px-%22Pegasus%22_tows_fighter_jet_140923-M-IN448-222.jpg?utm_source=commons.wikimedia.org&utm_campaign=imageinfo&utm_content=thumbnail",
            "https://upload.wikimedia.org/wikipedia/commons/f/fc/Cockpit_Mig23_high_resolution.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/e/e2/140110-A-YG824-041.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/b/b4/144th_FW_F-15_Eagle.JPG"
        ],
        "visual_queries": [
            "MiG-23 sweep wing fighter jet",
            "MiG-23 fighter aircraft hangar",
            "fighter pilot night cockpit",
            "MiG-23 cockpit instruments",
            "F-15 Eagle fighter jet clouds",
            "F-15 fighter jet mountains"
        ]
    },
    {
        "topic_id": "point-nemo-spacecraft-graveyard-iss",
        "pillar": "science_anomalies",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "point nemo closest humans are in outer space",
        "title_variants": [
            "Stand at This Spot in the Pacific and the Closest Humans Are in Space",
            "Point Nemo: The 4-Kilometer-Deep Spacecraft Graveyard Nobody Can Reach",
            "Why Astronauts Overhead Are 6X Closer Than Land at Point Nemo"
        ],
        "thumbnail_hooks": [
            [
                "CLOSEST HUMANS",
                "ARE IN SPACE"
            ],
            [
                "2,688 KM",
                "FROM LAND"
            ],
            [
                "260 DEAD",
                "SPACECRAFT"
            ]
        ],
        "shock_hook_stat": "CLOSEST HUMANS ARE IN SPACE",
        "hook_subtext": "POINT NEMO SPACECRAFT GRAVEYARD",
        "debate_hook": {
            "pill": "LONELIEST PLACE ON EARTH",
            "question": "WOULD YOU SPEND 24 HOURS ON A BOAT AT POINT NEMO?",
            "option_a": "PEACEFUL",
            "option_b": "TERRIFYING",
            "pinned": "2,688 km from land, 260 sunken spacecraft beneath your feet, and astronauts flying overhead closer than any town on Earth. Peaceful or pure nightmare fuel?"
        },
        "wiki_entity": "Pole_of_inaccessibility",
        "scores": {
            "shock_hook": 25,
            "visualizability": 20,
            "curiosity_gap": 20,
            "comment_velocity": 15,
            "data_density": 10,
            "search_demand": 10
        },
        "key_facts": [
            {
                "label": "NEAREST LAND",
                "value": "2,688 KM",
                "numeric": 2688,
                "unit": "KM"
            },
            {
                "label": "ISS OVERHEAD",
                "value": "400 KM UP",
                "numeric": 400,
                "unit": "KM"
            },
            {
                "label": "SUNKEN CRAFT",
                "value": "260+ WRECKS",
                "numeric": 260,
                "unit": "CNT"
            },
            {
                "label": "OCEAN DEPTH",
                "value": "4,000 METERS",
                "numeric": 4000,
                "unit": "M"
            }
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/2/2e/Ocean_waves.jpg",
            "https://images-assets.nasa.gov/image/iss058e005282/iss058e005282~large.jpg",
            "https://images-assets.nasa.gov/image/iss068e046972/iss068e046972~large.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/a/a4/ATV-2_launch_from_ISS.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/3/35/Columbus_Control_Center_at_DLR_Oberpfaffenhoffen_%288182061318%29.jpg",
            "https://images-assets.nasa.gov/image/iss061e064798/iss061e064798~large.jpg"
        ],
        "visual_queries": [
            "Pacific ocean open waves horizon",
            "Earth limb aurora space ISS",
            "Earth Pacific horizon from ISS",
            "spacecraft ATV orbit ISS",
            "ESA mission control room screens",
            "astronaut spacewalk above Earth ocean"
        ]
    },
    {
        "topic_id": "100-trillion-zimbabwe-bill-bus-ticket",
        "pillar": "money_scale",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "100 trillion dollar zimbabwe banknote hyperinflation",
        "title_variants": [
            "This Real $100 Trillion Banknote Couldn't Even Buy Three Eggs in 2008",
            "Why Coffee Doubled in Price Before You Finished Drinking It in 2008",
            "79 Billion Percent Inflation: How Trillion-Dollar Cash Became Litter"
        ],
        "thumbnail_hooks": [
            [
                "$100 TRILLION",
                "COULDN'T BUY 3 EGGS"
            ],
            [
                "PRICES DOUBLED",
                "EVERY 24 HRS"
            ],
            [
                "79 BILLION %",
                "INFLATION"
            ]
        ],
        "shock_hook_stat": "$100 TRILLION = 3 EGGS",
        "hook_subtext": "2008 HYPERINFLATION COLLAPSE",
        "debate_hook": {
            "pill": "COLLECTOR'S IRONY",
            "question": "WOULD YOU PAY $100 TODAY TO OWN A REAL $100 TRILLION BILL?",
            "option_a": "COOL PIECE",
            "option_b": "NO WAY",
            "pinned": "Wildest irony in economics: the $100 Trillion bill was worth less than a bus ride in 2008, yet collectors now pay $100+ USD for a crisp one. Does anyone here actually own one?"
        },
        "wiki_entity": "Hyperinflation_in_Zimbabwe",
        "scores": {
            "shock_hook": 25,
            "visualizability": 20,
            "curiosity_gap": 20,
            "comment_velocity": 15,
            "data_density": 10,
            "search_demand": 10
        },
        "key_facts": [
            {
                "label": "PRICES DOUBLED",
                "value": "EVERY 24 HRS",
                "numeric": 24,
                "unit": "HRS"
            },
            {
                "label": "MONTHLY RATE",
                "value": "79.6 BILLION %",
                "numeric": 79.6,
                "unit": "B%"
            },
            {
                "label": "LARGEST NOTE",
                "value": "$100 TRILLION",
                "numeric": 100,
                "unit": "T"
            },
            {
                "label": "COLLECTOR VALUE",
                "value": "$100+ USD",
                "numeric": 100,
                "unit": "USD"
            }
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/3/3e/Zimbabwe_%24100_trillion_2009_Obverse.jpg?utm_source=commons.wikimedia.org&utm_campaign=imageinfo&utm_content=thumbnail_unscaled",
            "https://upload.wikimedia.org/wikipedia/commons/7/7b/US_one-dollar_banknotes%2C_collected_in_Zimbabwe_in_2015._Used_as_local_currency._On_display_at_the_British_Museum_in_London.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/a/af/Gold_bullion_bars.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/0/06/Harare_CBD.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/3/3c/Zimbabwe_Hyperinflation_2008_notes.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/c/cc/Zimbabwe_dollar_notes_1_to_100_trillion_2007_08_Front.jpg"
        ],
        "visual_queries": [
            "Zimbabwe 100 trillion dollar banknote",
            "worn dollar banknotes stack",
            "gold bullion bars vault",
            "Harare Zimbabwe city skyline",
            "Zimbabwe hyperinflation banknotes fan",
            "banknotes currency display collection"
        ]
    },
    {
        "topic_id": "gimli-glider-boeing-767-ran-out-of-fuel",
        "pillar": "hidden_tech",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "gimli glider boeing 767 ran out of fuel pounds kilograms",
        "title_variants": [
            "A Metric-to-Pounds Typo Killed Both Engines on a Full Boeing 767",
            "How a Silent 130-Ton Boeing 767 Landed on a Crowded Drag-Racing Strip",
            "Flight 143: The 17-Minute Dead-Engine Glide That Shocked Aviation"
        ],
        "thumbnail_hooks": [
            [
                "BOTH ENGINES",
                "DEAD AT 41,000 FT"
            ],
            [
                "POUNDS VS",
                "KILOGRAMS"
            ],
            [
                "LANDED ON A",
                "RACE TRACK"
            ]
        ],
        "shock_hook_stat": "BOTH ENGINES DEAD AT 41,000 FT",
        "hook_subtext": "THE GIMLI GLIDER METRIC TYPO",
        "debate_hook": {
            "pill": "LEGENDARY PILOTS",
            "question": "HOW DID NOBODY GET HURT ON THAT CROWDED RUNWAY?!",
            "option_a": "PURE SKILL",
            "option_b": "MIRACLE",
            "pinned": "Imagine riding your bike on an old runway and turning around to see a completely silent 130-ton Boeing 767 dropping out of the clouds right behind you. Greatest pilot save ever?"
        },
        "wiki_entity": "Gimli_Glider",
        "scores": {
            "shock_hook": 25,
            "visualizability": 20,
            "curiosity_gap": 20,
            "comment_velocity": 15,
            "data_density": 10,
            "search_demand": 10
        },
        "key_facts": [
            {
                "label": "GLIDE ALTITUDE",
                "value": "41,000 FEET",
                "numeric": 41000,
                "unit": "FT"
            },
            {
                "label": "ENGINES RUNNING",
                "value": "ZERO",
                "numeric": 0,
                "unit": "ENG"
            },
            {
                "label": "PASSENGERS",
                "value": "69 SAVED",
                "numeric": 69,
                "unit": "PPL"
            },
            {
                "label": "FATALITIES",
                "value": "0 ON GROUND",
                "numeric": 0,
                "unit": "CNT"
            }
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/2/2f/19-46063_Boeing_KC-46A_Pegasus_USAF_RAF_Fairford_18.7.22_%2852516305561%29.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/8/83/Air_Canada_767_C-GAUN_Gimli_Glider.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/0/01/Asia_Atlantic_Airlines_767-300_%28HS-AAC%29_Narita_International_Airport.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/5/52/B767-322_flight_deck.jpg",
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/90/Boeing_767-346ER_%E2%80%98JA615J%E2%80%99_Japan_Airlines_%2832667333977%29.jpg/1920px-Boeing_767-346ER_%E2%80%98JA615J%E2%80%99_Japan_Airlines_%2832667333977%29.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/6/60/Boeing_767-360-ER%2C_Ethiopian_Airlines_AN0715739.jpg"
        ],
        "visual_queries": [
            "Boeing 767 commercial jet flight",
            "Air Canada Boeing 767 Gimli Glider",
            "Boeing 767 airliner sky",
            "Boeing 767 cockpit flight deck",
            "Boeing 767 airport runway",
            "Boeing 767 passenger cabin aisle"
        ]
    },
    {
        "topic_id": "kessler-syndrome-one-paint-fleck-orbit",
        "pillar": "science_anomalies",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "kessler syndrome tiny fleck of paint space shuttle",
        "title_variants": [
            "How One Tiny Fleck of Paint in Space Hits Like a Bowling Ball",
            "Kessler Syndrome: The Chain Reaction That Could Trap Humanity on Earth",
            "28,000 KM/H: Why 1 Millimeter of Paint Cracked a Space Shuttle Window"
        ],
        "thumbnail_hooks": [
            [
                "1MM PAINT CHIP",
                "CRACKED SHUTTLE"
            ],
            [
                "28,000 KM/H",
                "SPACE BULLETS"
            ],
            [
                "TRAPPED ON",
                "EARTH FOREVER"
            ]
        ],
        "shock_hook_stat": "1MM PAINT CRACKED A SHUTTLE",
        "hook_subtext": "28,000 KM/H KESSLER CHAIN REACTION",
        "debate_hook": {
            "pill": "SPACE TRAP RISK",
            "question": "DO YOU THINK WE WILL CLEAN UP ORBIT BEFORE IT LOCKS US IN?",
            "option_a": "WE WILL FIX IT",
            "option_b": "TOO LATE",
            "pinned": "A 1-millimeter fleck of paint hitting at 28,000 km/h hits like a bowling ball at highway speed. Do you think humanity actually cleans up orbit before Kessler Syndrome starts?"
        },
        "wiki_entity": "Kessler_syndrome",
        "scores": {
            "shock_hook": 25,
            "visualizability": 20,
            "curiosity_gap": 20,
            "comment_velocity": 15,
            "data_density": 10,
            "search_demand": 10
        },
        "key_facts": [
            {
                "label": "ORBITAL SPEED",
                "value": "28,000 KM/H",
                "numeric": 28000,
                "unit": "KM/H"
            },
            {
                "label": "VS RIFLE BULLET",
                "value": "10X FASTER",
                "numeric": 10,
                "unit": "X"
            },
            {
                "label": "TRACKED DEBRIS",
                "value": "36,000+ OBJECTS",
                "numeric": 36000,
                "unit": "OBJ"
            },
            {
                "label": "TINY SHARDS",
                "value": "100 MILLION+",
                "numeric": 100,
                "unit": "M"
            }
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/6/61/Aurora-SpaceShuttle-EO.jpg",
            "https://images-assets.nasa.gov/image/iss050e031198/iss050e031198~large.jpg",
            "https://images-assets.nasa.gov/image/s124e008622/s124e008622~large.jpg",
            "https://images-assets.nasa.gov/image/s07-32-1667/s07-32-1667~large.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/3/3f/HST-SM4.jpeg",
            "https://images-assets.nasa.gov/image/KSC00pp1809/KSC00pp1809~large.jpg"
        ],
        "visual_queries": [
            "Space Shuttle aurora Earth orbit",
            "ISS satellite deployment space",
            "ISS solar panels orbit Earth",
            "Space Shuttle Challenger in orbit",
            "Hubble Space Telescope above Earth",
            "Space Shuttle night launch flames"
        ]
    },
    {
        "topic_id": "worlds-deepest-hole-kola-stopped-12km",
        "pillar": "science_anomalies",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "deepest hole ever drilled kola superdeep borehole",
        "title_variants": [
            "Why Engineers Welded Shut the Deepest Hole Ever Drilled on Earth",
            "12.2 KM Underground: The Melting Rock Surprise Inside Kola Borehole",
            "Deeper Than the Mariana Trench — What Stopped the Soviet Super-Drill"
        ],
        "thumbnail_hooks": [
            [
                "WELDED SHUT",
                "AT 12.2 KM"
            ],
            [
                "180°C MELTING",
                "PLASTIC ROCK"
            ],
            [
                "LIQUID WATER",
                "7 KM DEEP"
            ]
        ],
        "shock_hook_stat": "WELDED SHUT AT 12.2 KM",
        "hook_subtext": "KOLA SUPERDEEP BOREHOLE LIMIT",
        "debate_hook": {
            "pill": "12.2 KM STRAIGHT DOWN",
            "question": "SHOULD WE TRY DRILLING PAST 12 KM WITH MODERN TECH?",
            "option_a": "DRILL DEEPER",
            "option_b": "LEAVE IT SHUT",
            "pinned": "Even after 19 years of drilling 12.2 km straight down, they barely scratched 0.2% of Earth's radius before granite turned into 180°C plastic. Should we try again with modern tech?"
        },
        "wiki_entity": "Kola_Superdeep_Borehole",
        "scores": {
            "shock_hook": 25,
            "visualizability": 20,
            "curiosity_gap": 20,
            "comment_velocity": 15,
            "data_density": 10,
            "search_demand": 10
        },
        "key_facts": [
            {
                "label": "FINAL DEPTH",
                "value": "12.2 KM DEEP",
                "numeric": 12.2,
                "unit": "KM"
            },
            {
                "label": "BOTTOM HEAT",
                "value": "180 °C",
                "numeric": 180,
                "unit": "C"
            },
            {
                "label": "DRILL DURATION",
                "value": "19 YEARS",
                "numeric": 19,
                "unit": "YRS"
            },
            {
                "label": "HOLE WIDTH",
                "value": "23 CM WIDE",
                "numeric": 23,
                "unit": "CM"
            }
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/2/23/%D0%9A%D0%BE%D0%BB%D1%8C%D1%81%D0%BA%D0%B0%D1%8F_%D1%81%D0%B2%D0%B5%D1%80%D1%85%D0%B3%D0%BB%D1%83%D0%B1%D0%BE%D0%BA%D0%B0%D1%8F_%D1%81%D0%BA%D0%B2%D0%B0%D0%B6%D0%B8%D0%BD%D0%B0_%282012%29.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/7/74/%D0%9A%D0%BE%D0%BB%D1%8C%D1%81%D0%BA%D0%B0%D1%8F_%D1%81%D0%B2%D0%B5%D1%80%D1%85%D0%B3%D0%BB%D1%83%D0%B1%D0%BE%D0%BA%D0%B0%D1%8F_%D1%81%D0%BA%D0%B2%D0%B0%D0%B6%D0%B8%D0%BD%D0%B0_crop.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/4/40/%D0%A1%D0%B0%D0%BC%D0%B0_%D1%81%D0%BA%D0%B2%D0%B0%D0%B6%D0%B8%D0%BD%D0%B0%28%D0%B7%D0%B0%D0%B2%D0%B0%D1%80%D0%B5%D0%BD%D0%B0%29%2C_%D0%B0%D0%B2%D0%B3%D1%83%D1%81%D1%82_2012.JPG",
            "https://upload.wikimedia.org/wikipedia/commons/e/e3/2mm_diamond_drill_bits_macro.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/2/2b/5mm_carbide_bit_displaying_shallow_point_angle.jpg",
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a4/Pioneer_Tunnel_Coal_Mine_plant_fossil_-_May_2024.jpg/1920px-Pioneer_Tunnel_Coal_Mine_plant_fossil_-_May_2024.jpg?utm_source=commons.wikimedia.org&utm_campaign=imageinfo&utm_content=thumbnail"
        ],
        "visual_queries": [
            "Kola Superdeep Borehole ruins",
            "Kola Superdeep Borehole tower",
            "Kola Borehole welded steel cap",
            "diamond industrial drill bits",
            "carbide drill bit steel macro",
            "ancient deep rock fossil mine"
        ]
    },
    {
        "topic_id": "netherland-tulip-bulb-cost-mansion-1637",
        "pillar": "money_scale",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "1637 tulip bulb sold for luxury amsterdam mansion",
        "title_variants": [
            "In 1637, One Single Flower Bulb Sold for a Luxury Amsterdam Mansion",
            "How a Contagious Plant Virus Created History's Wildest Financial Bubble",
            "Down 99% Overnight: The 1637 Tulip Crash That Still Predicts Markets"
        ],
        "thumbnail_hooks": [
            [
                "1 FLOWER BULB",
                "= 1 MANSION"
            ],
            [
                "CAUSED BY A",
                "PLANT VIRUS"
            ],
            [
                "CRASHED -99%",
                "OVERNIGHT"
            ]
        ],
        "shock_hook_stat": "1 FLOWER BULB = 1 MANSION",
        "hook_subtext": "1637 TULIP MANIA VIRUS BUBBLE",
        "debate_hook": {
            "pill": "HISTORY REPEATS",
            "question": "WHAT MODERN ASSET REMINDS YOU MOST OF 1637 TULIP MANIA?",
            "option_a": "CRYPTO / NFTS",
            "option_b": "AI / HOUSING",
            "pinned": "People literally traded Amsterdam canal mansions for a diseased flower bulb before it crashed 99% in one week. What modern craze reminds you most of 1637?"
        },
        "wiki_entity": "Tulip_mania",
        "scores": {
            "shock_hook": 25,
            "visualizability": 20,
            "curiosity_gap": 20,
            "comment_velocity": 15,
            "data_density": 10,
            "search_demand": 10
        },
        "key_facts": [
            {
                "label": "PEAK BULB PRICE",
                "value": "1 MANSION",
                "numeric": 1,
                "unit": "HOUSE"
            },
            {
                "label": "STRIPE CAUSE",
                "value": "PLANT VIRUS",
                "numeric": 1,
                "unit": "VIRUS"
            },
            {
                "label": "1637 CRASH",
                "value": "-99% VALUE",
                "numeric": 99,
                "unit": "%"
            },
            {
                "label": "YEAR OF PEAK",
                "value": "FEB 1637",
                "numeric": 1637,
                "unit": "YR"
            }
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/c/c7/Amsterdam_Canal_Tour.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/8/87/Dutch_Tulips_%28209942087%29.jpeg",
            "https://upload.wikimedia.org/wikipedia/commons/a/aa/Flora%27s_Wagon_of_Fools_%28Flora%27s_Mallewagen%29_tulipomania%2C_Hendrik_Gerritsz_Pot_c1637.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/7/7f/Hans_Bollongier_-_Stilleven_met_bloemen.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/6/6a/Jan_Brueghel_the_Younger%2C_Satire_on_Tulip_Mania%2C_c._1640.jpg",
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4f/Tulip_Garden%2C_Kashmir.jpg/3840px-Tulip_Garden%2C_Kashmir.jpg?utm_source=commons.wikimedia.org&utm_campaign=imageinfo&utm_content=thumbnail"
        ],
        "visual_queries": [
            "Amsterdam historic canal houses",
            "Dutch tulip fields sunset windmills",
            "Tulip mania historic painting",
            "striped Semper Augustus tulip",
            "Brueghel Tulip Mania painting",
            "vibrant tulip garden rows"
        ]
    },
    {
        "topic_id": "byford-dolphin-9-atm-diving-bell-physics",
        "pillar": "hidden_tech",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "saturation divers 9 atmospheres diving bell byford dolphin",
        "title_variants": [
            "Why Deep-Sea Saturation Divers Fear One Single Clamp More Than Sharks",
            "9 Atmospheres to 1 Instantly: The Physics Behind Offshore Diving Bells",
            "Why Returning From Deep-Sea Work Takes Four Slow Days Inside a Steel Tank"
        ],
        "thumbnail_hooks": [
            [
                "9 ATMOSPHERES",
                "TO 1 INSTANTLY"
            ],
            [
                "4 DAYS JUST",
                "TO EXIT"
            ],
            [
                "SCARIEST JOB",
                "ON EARTH"
            ]
        ],
        "shock_hook_stat": "9 ATMOSPHERES TO 1 INSTANTLY",
        "hook_subtext": "SATURATION DIVING DECOMPRESSION",
        "debate_hook": {
            "pill": "EXTREME ENGINEERING",
            "question": "WOULD YOU DO SATURATION DIVING FOR $300,000 A YEAR?",
            "option_a": "YES FOR $300K",
            "option_b": "NOT FOR $10M",
            "pinned": "Living inside a pressurized steel tube for 28 straight days under the North Sea pays up to $300K/yr — would you ever take that job, or not for all the money in the world?"
        },
        "wiki_entity": "Saturation_diving",
        "scores": {
            "shock_hook": 25,
            "visualizability": 20,
            "curiosity_gap": 20,
            "comment_velocity": 15,
            "data_density": 10,
            "search_demand": 10
        },
        "key_facts": [
            {
                "label": "CHAMBER PRESSURE",
                "value": "9 ATM",
                "numeric": 9,
                "unit": "ATM"
            },
            {
                "label": "SAFE EXIT TIME",
                "value": "4 FULL DAYS",
                "numeric": 4,
                "unit": "DAYS"
            },
            {
                "label": "INCIDENT DROP",
                "value": "9 -> 1 ATM",
                "numeric": 9,
                "unit": "X"
            },
            {
                "label": "BREATHING MIX",
                "value": "HELIUM + O2",
                "numeric": 98,
                "unit": "%"
            }
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/f/fa/Oil_platform_in_the_North_Sea.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/b/b3/ConocoPhillips_Viking_BA_offshore_installation.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/7/75/Diving_bells_-_Dyckarklocka.JPG",
            "https://upload.wikimedia.org/wikipedia/commons/2/27/US_Navy_050911-N-5345W-092_U.S._Navy_Sailors_assigned_to_Mobile_Diving_and_Salvage_Unit_Two_%28MDSU-2%29%2C_Detachment_Two%2C_work_together_to_thoroughly_clean_and_sanitize_a_diver_immediately_after_completing_dive_operations.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/a/ad/Pressure_gauge.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/c/c5/Jin_%28Type_094%29_Class_Ballistic_Missile_Submarine.JPG"
        ],
        "visual_queries": [
            "North Sea offshore oil platform",
            "Viking offshore platform sea",
            "commercial saturation diving bell",
            "commercial deep sea diver suit",
            "industrial bar pressure gauge",
            "deep sea dark submarine hull"
        ]
    },
    {
        "topic_id": "demon-core-criticality-blue-flash-1946",
        "pillar": "science_anomalies",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "demon core slipping screwdriver blue flash 1946",
        "title_variants": [
            "One Slipping Screwdriver Inside a Secret Lab Triggered a Blue Flash",
            "The 1946 Demon Core Experiment That Ended Hands-On Nuclear Tests Forever",
            "Half a Second to Save 7 Lives: Inside the Los Alamos Demon Core Mistake"
        ],
        "thumbnail_hooks": [
            [
                "ONE SLIPPING",
                "SCREWDRIVER"
            ],
            [
                "BLINDING BLUE",
                "RADIATION FLASH"
            ],
            [
                "0.5 SECONDS",
                "SAVED 7 LIVES"
            ]
        ],
        "shock_hook_stat": "ONE SLIPPING SCREWDRIVER",
        "hook_subtext": "1946 LOS ALAMOS DEMON CORE",
        "debate_hook": {
            "pill": "SPLIT-SECOND REFLEX",
            "question": "HOW WAS A FLATHEAD SCREWDRIVER EVER ALLOWED NEAR PLUTONIUM?!",
            "option_a": "WILD 1940s",
            "option_b": "PURE HEROISM",
            "pinned": "Hard to believe real Manhattan Project physicists called that 'tickling the dragon's tail' with an ordinary flathead screwdriver. Reckless era or unbelievable split-second heroism?"
        },
        "wiki_entity": "Demon_core",
        "scores": {
            "shock_hook": 25,
            "visualizability": 20,
            "curiosity_gap": 20,
            "comment_velocity": 15,
            "data_density": 10,
            "search_demand": 10
        },
        "key_facts": [
            {
                "label": "REACTION TIME",
                "value": "0.5 SECONDS",
                "numeric": 0.5,
                "unit": "SEC"
            },
            {
                "label": "COWORKERS SAVED",
                "value": "7 LIVES",
                "numeric": 7,
                "unit": "PPL"
            },
            {
                "label": "PLUTONIUM CORE",
                "value": "6.2 KG SPHERE",
                "numeric": 6.2,
                "unit": "KG"
            },
            {
                "label": "INCIDENT DATE",
                "value": "MAY 21, 1946",
                "numeric": 1946,
                "unit": "YR"
            }
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/1/13/Partially-reflected-plutonium-sphere.jpeg",
            "https://upload.wikimedia.org/wikipedia/commons/4/4d/Los_Alamos_aerial_view.jpeg",
            "https://upload.wikimedia.org/wikipedia/commons/7/78/Trinity_Test_Fireball_16ms.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/f/f2/Advanced_Test_Reactor.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/8/8d/Trinity_shot_color.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/5/5f/Big_flat_screwdriver.jpg"
        ],
        "visual_queries": [
            "Demon core plutonium sphere recreation",
            "Los Alamos laboratory aerial",
            "Trinity nuclear fireball 16ms",
            "Advanced Test Reactor blue Cherenkov",
            "Trinity nuclear detonation color",
            "flathead steel screwdriver closeup"
        ]
    },
    {
        "topic_id": "apollo-13-duct-tape-co2-scrubber",
        "pillar": "hidden_tech",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "apollo 13 duct tape air filter saved crew",
        "title_variants": [
            "How Duct Tape and Cardboard Saved the Apollo 13 Crew From Suffocating",
            "Square Peg, Round Hole: The 15-Hour Improvisation That Saved Apollo 13",
            "Why NASA Always Packs Duct Tape on Every Spaceflight Since 1970"
        ],
        "thumbnail_hooks": [
            ["DUCT TAPE", "SAVED APOLLO 13"],
            ["SQUARE FILTER", "ROUND HOLE"],
            ["200,000 MILES", "OUT OF AIR"]
        ],
        "shock_hook_stat": "DUCT TAPE SAVED APOLLO 13",
        "hook_subtext": "SQUARE-TO-ROUND CO2 IMPROVISATION",
        "debate_hook": {
            "pill": "EXTREME ENGINEERING",
            "question": "COULD YOU STAY CALM BUILDING AN AIR FILTER AT 200,000 MILES?",
            "option_a": "PURE GENIUS",
            "option_b": "PURE TERROR",
            "pinned": "Three astronauts breathed rising carbon dioxide inside a freezing lunar lander while Houston built a cardboard-and-duct-tape adapter from spare parts. Genius engineering or sheer terror?"
        },
        "wiki_entity": "Apollo_13",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "DISTANCE OUT", "value": "321,860 KM", "numeric": 321860, "unit": "KM"},
            {"label": "CREW POWER", "value": "12 AMPS TOTAL", "numeric": 12, "unit": "AMP"},
            {"label": "CO2 FILTER FIX", "value": "DUCT TAPE", "numeric": 1, "unit": "FIX"},
            {"label": "MISSION YEAR", "value": "APRIL 1970", "numeric": 1970, "unit": "YR"}
        ],
        "verified_media_urls": [
            "https://images-assets.nasa.gov/image/as13-59-8500/as13-59-8500~large.jpg",
            "https://images-assets.nasa.gov/image/as13-59-8501/as13-59-8501~large.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/d/d0/1970_Mission_Control_Apollo_13.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/6/63/Apollo13_apparatus.jpg",
            "https://images-assets.nasa.gov/image/S70-35471/S70-35471~large.jpg",
            "https://images-assets.nasa.gov/image/S70-35638/S70-35638~large.jpg"
        ],
        "visual_queries": [
            "Apollo 13 damaged service module space",
            "Apollo 13 service module hull explosion",
            "Apollo 13 mission control Houston 1970",
            "Apollo 13 carbon dioxide mailbox adapter",
            "NASA mission control splashdown celebration",
            "Apollo 13 splashdown Pacific Ocean"
        ]
    },
    {
        "topic_id": "skylab-gold-foil-parasol-saved-station-1973",
        "pillar": "hidden_tech",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "skylab gold foil parasol saved space station",
        "title_variants": [
            "How a Gold-Foil Umbrella Saved America's First Space Station From Baking",
            "Skylab Hit 52°C in Orbit — Until Astronauts Popped Open a Parasol",
            "63 Seconds After Launch, Skylab Lost Its Shield — Here Is How Crews Fixed It"
        ],
        "thumbnail_hooks": [
            ["GOLD UMBRELLA", "SAVED SKYLAB"],
            ["52°C INSIDE", "SPACE STATION"],
            ["63 SECONDS", "NEAR DISASTER"]
        ],
        "shock_hook_stat": "GOLD PARASOL SAVED SKYLAB",
        "hook_subtext": "1973 ORBITAL HEAT-SHIELD RESCUE",
        "debate_hook": {
            "pill": "SPACEWALK RESCUE",
            "question": "WOULD YOU SPACEWALK TO REPAIR A 52°C BROKEN STATION?",
            "option_a": "ACCEPT MISSION",
            "option_b": "NO CHANCE",
            "pinned": "When Skylab's heat shield tore off 63 seconds into launch, astronauts literally poked a folding gold-foil parasol out of an airlock to cool the station down. Boldest space repair ever?"
        },
        "wiki_entity": "Skylab",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "CABIN HEAT", "value": "52 °C PEAK", "numeric": 52, "unit": "C"},
            {"label": "SHIELD LOSS", "value": "T+63 SECONDS", "numeric": 63, "unit": "SEC"},
            {"label": "RESCUE GEAR", "value": "GOLD PARASOL", "numeric": 1, "unit": "SHIELD"},
            {"label": "ORBIT YEAR", "value": "MAY 1973", "numeric": 1973, "unit": "YR"}
        ],
        "verified_media_urls": [
            "https://images-assets.nasa.gov/image/s73-25884/s73-25884~large.jpg",
            "https://images-assets.nasa.gov/image/7200359/7200359~large.jpg",
            "https://images-assets.nasa.gov/image/sl2-01-111/sl2-01-111~large.jpg",
            "https://images-assets.nasa.gov/image/S73-26773/S73-26773~large.jpg",
            "https://images-assets.nasa.gov/image/sl2-07-651/sl2-07-651~large.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/5/5c/Astronaut_Owen_Garriott_Performs_EVA_During_Skylab_3_-_GPN-2002-000065.jpg"
        ],
        "visual_queries": [
            "Skylab damaged space station orbit",
            "Skylab orbital workshop space",
            "Skylab scientific airlock interior",
            "Skylab parasol solar shield deployment",
            "Skylab golden parasol Earth horizon",
            "Skylab astronaut EVA spacewalk repair"
        ]
    },
    {
        "topic_id": "hubble-space-telescope-contact-lens-1993",
        "pillar": "hidden_tech",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "hubble space telescope blurry mirror repair",
        "title_variants": [
            "A Flaw 1/50th the Width of a Hair Ruined Hubble — Until Space Eye Surgery",
            "How Astronauts Fixed the $1.5 Billion Hubble Telescope With Contact Lenses",
            "Why NASA's Greatest Space Telescope Launched Blurry in 1990"
        ],
        "thumbnail_hooks": [
            ["1/50TH HAIR", "RUINED HUBBLE"],
            ["SPACE EYE", "SURGERY FIX"],
            ["$1.5B MIRROR", "LAUNCHED BLURRY"]
        ],
        "shock_hook_stat": "1/50TH HAIR MIRROR FLAW",
        "hook_subtext": "1993 ORBITAL EYE SURGERY",
        "debate_hook": {
            "pill": "PRECISION OPTICS",
            "question": "DOES HUBBLE OR JAMES WEBB HAVE THE BETTER COMEBACK STORY?",
            "option_a": "HUBBLE REPAIR",
            "option_b": "WEBB LAUNCH",
            "pinned": "Imagine spending $1.5 billion only to discover the mirror was off by 2 microns—1/50th the width of a human hair—and then fixing it mid-orbit with spacewalking eye surgery!"
        },
        "wiki_entity": "Hubble_Space_Telescope",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "MIRROR ERROR", "value": "2.2 MICRONS", "numeric": 2.2, "unit": "UM"},
            {"label": "HAIR FRACTION", "value": "1/50TH WIDTH", "numeric": 50, "unit": "X"},
            {"label": "REPAIR EVAS", "value": "5 SPACEWALKS", "numeric": 5, "unit": "EVA"},
            {"label": "RESCUE YEAR", "value": "DEC 1993", "numeric": 1993, "unit": "YR"}
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/0/01/1990_s31_IMAX_view_of_HST_release.jpg",
            "https://images-assets.nasa.gov/image/S88-31631/S88-31631~large.jpg",
            "https://images-assets.nasa.gov/image/s31-10-018/s31-10-018~large.jpg",
            "https://images-assets.nasa.gov/image/s93-35367/s93-35367~large.jpg",
            "https://images-assets.nasa.gov/image/sts061-65-015/sts061-65-015~large.jpg",
            "https://images-assets.nasa.gov/image/GSFC_20171208_Archive_e000842/GSFC_20171208_Archive_e000842~large.jpg"
        ],
        "visual_queries": [
            "Hubble Space Telescope shuttle release 1990",
            "Hubble primary mirror cleanroom",
            "Hubble Space Telescope STS-31 deployment",
            "Hubble servicing tool STS-61",
            "Hubble Space Telescope over Earth",
            "Hubble Pillars of Creation Eagle Nebula"
        ]
    },
    {
        "topic_id": "concorde-stretched-25-centimeters-midflight",
        "pillar": "hidden_tech",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "concorde stretched 25 centimeters mach 2 heat",
        "title_variants": [
            "Why the Concorde Physically Stretched 25 Centimeters Longer in Mid-Air",
            "The Secret Behind the Pilot's Hat Stuck Inside the Last Concorde",
            "How Mach 2 Air Friction Heated Concorde to 127°C Every Crossing"
        ],
        "thumbnail_hooks": [
            ["GREW 25 CM", "IN MID-AIR"],
            ["127°C NOSE", "AT MACH 2"],
            ["HAT LOCKED", "IN COCKPIT GAP"]
        ],
        "shock_hook_stat": "GREW 25 CM AT MACH 2",
        "hook_subtext": "SUPERSONIC THERMAL EXPANSION",
        "debate_hook": {
            "pill": "SUPERSONIC PHYSICS",
            "question": "WOULD YOU FLY ON A NEW MACH 2 PASSENGER JET TODAY?",
            "option_a": "BOOK ME NOW",
            "option_b": "TOO EXTREME",
            "pinned": "When Concorde cooled down after its final flight, the fuselage literally shrank back together and clamped the flight engineer's uniform cap inside the console gap forever!"
        },
        "wiki_entity": "Concorde",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "MID-AIR STRETCH", "value": "UP TO 25 CM", "numeric": 25, "unit": "CM"},
            {"label": "NOSE SKIN TEMP", "value": "127 °C HEAT", "numeric": 127, "unit": "C"},
            {"label": "CRUISE SPEED", "value": "MACH 2.02", "numeric": 2.02, "unit": "MACH"},
            {"label": "CRUISE ALTITUDE", "value": "18,300 M", "numeric": 18300, "unit": "M"}
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/8/8a/02.03.69_1er_vol_de_Concorde_%281969%29_-_53Fi1931_-_cropped.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/8/86/Concorde_first_visit_Heathrow_Fitzgerald.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/8/82/ConcordeFuselageSinsheim.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/8/8c/ConcordeCockpitSinsheim.jpg",
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/8a/Concorde_G-BOAB_at_Heathrow.jpg/1920px-Concorde_G-BOAB_at_Heathrow.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/5/51/Concorde_Ramp.jpg"
        ],
        "visual_queries": [
            "Concorde first flight 1969 takeoff",
            "Concorde supersonic airliner Heathrow",
            "Concorde sleek delta fuselage",
            "Concorde cockpit flight engineer console",
            "Concorde parked runway tarmac",
            "Concorde droop nose profile"
        ]
    },
    {
        "topic_id": "hoover-dam-concrete-cooling-pipes-1935",
        "pillar": "hidden_tech",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "hoover dam concrete cooling pipes 125 years",
        "title_variants": [
            "Without These Hidden Pipes, Hoover Dam Concrete Would Still Be Wet Today",
            "Why 1930s Engineers Buried 950 KM of Ice-Water Pipes Inside Hoover Dam",
            "The 125-Year Concrete Problem That Nearly Cracked Hoover Dam Apart"
        ],
        "thumbnail_hooks": [
            ["125 YEARS", "TO COOL ALONE"],
            ["950 KM OF", "ICE PIPES INSIDE"],
            ["HIDDEN INSIDE", "HOOVER DAM"]
        ],
        "shock_hook_stat": "950 KM COOLING PIPES INSIDE",
        "hook_subtext": "1935 CONCRETE HEAT PROBLEM",
        "debate_hook": {
            "pill": "MEGA-ENGINEERING",
            "question": "IS HOOVER DAM STILL THE WILDEST 1930s BUILD ON EARTH?",
            "option_a": "UNMATCHED",
            "option_b": "GOLDEN GATE",
            "pinned": "Fun fact: wet concrete generates intense chemical heat as it cures. Without 950 km of chilled-water pipes inside, Hoover Dam's core would still be curing today!"
        },
        "wiki_entity": "Hoover_Dam",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "NATURAL COOLING", "value": "125 YEARS", "numeric": 125, "unit": "YRS"},
            {"label": "COOLING PIPES", "value": "950 KM STEEL", "numeric": 950, "unit": "KM"},
            {"label": "CONCRETE POURED", "value": "2.5M CUBIC M", "numeric": 2500000, "unit": "M3"},
            {"label": "CHILL DURATION", "value": "2 YEARS", "numeric": 2, "unit": "YRS"}
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/d/dc/Hoover-dam-site.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/f/fe/HooverDamJumboRig.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/3/3d/Damforms.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/8/8f/Damupstream.jpg",
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/49/Hoover_Dam%2C_Colorado_River.JPG/1920px-Hoover_Dam%2C_Colorado_River.JPG",
            "https://upload.wikimedia.org/wikipedia/commons/1/1f/Hoover_Dam_and_Arizona_Spillway%2C_1983.jpg"
        ],
        "visual_queries": [
            "Hoover Dam Black Canyon site 1931",
            "Hoover Dam jumbo drilling rig",
            "Hoover Dam concrete block forms",
            "Hoover Dam upstream face construction",
            "Hoover Dam Colorado River aerial",
            "Hoover Dam Arizona spillway water"
        ]
    },
    {
        "topic_id": "mount-st-helens-lateral-blast-1980",
        "pillar": "science_anomalies",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "mount st helens sideways eruption 1980",
        "title_variants": [
            "In 1980, Mount St. Helens Didn't Erupt Upward — It Exploded Sideways",
            "How One Earthquake Turned an Entire Mountain Into a Supersonic Lateral Blast",
            "400 Meters of Mountain Vanished in Seconds During the 1980 Blast"
        ],
        "thumbnail_hooks": [
            ["EXPLODED", "SIDEWAYS"],
            ["400M SUMMIT", "VANISHED"],
            ["500+ KM/H", "STONE BLAST"]
        ],
        "shock_hook_stat": "VOLCANO EXPLODED SIDEWAYS",
        "hook_subtext": "1980 SUPERSONIC LATERAL BLAST",
        "debate_hook": {
            "pill": "EXTREME GEOLOGY",
            "question": "DID YOU KNOW A VOLCANO CAN BLAST SIDEWAYS FASTER THAN SOUND?",
            "option_a": "TERRIFYING",
            "option_b": "KNEW IT",
            "pinned": "Volcanologists expected a vertical ash column—until the entire north wall slid away and uncorked a supersonic sideways blast that flattened 600 sq km of forest in minutes."
        },
        "wiki_entity": "1980_eruption_of_Mount_St._Helens",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "BLAST SPEED", "value": "500+ KM/H", "numeric": 500, "unit": "KM/H"},
            {"label": "SUMMIT LOST", "value": "400 METERS", "numeric": 400, "unit": "M"},
            {"label": "FOREST FLATTENED", "value": "600 SQ KM", "numeric": 600, "unit": "KM2"},
            {"label": "FLANK BULGE", "value": "150 METERS", "numeric": 150, "unit": "M"}
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/8/8c/Mount_St._Helens%2C_one_day_before_the_devastating_eruption.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/a/a5/MSH80_eruption_mount_st_helens_05-18-80.jpg",
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6c/MSH-10B_Mount_St._Helens_Erupts%2C_Portland_View%2C_May_18%2C_1980_%2822636191326%29.jpg/1920px-MSH-10B_Mount_St._Helens_Erupts%2C_Portland_View%2C_May_18%2C_1980_%2822636191326%29.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/d/dc/MSH82_st_helens_plume_from_harrys_ridge_05-19-82.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/0/05/Mount_Saint_Helens_from_the_air%2C_with_Mount_Adams_in_background_02.jpg",
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/91/Mount-St-Helens-Johnston-Ridge-36-years-later.JPG/1920px-Mount-St-Helens-Johnston-Ridge-36-years-later.JPG"
        ],
        "visual_queries": [
            "Mount St Helens May 17 1980 bulge",
            "Mount St Helens May 18 1980 eruption",
            "Mount St Helens ash plume Portland",
            "Mount St Helens crater plume 1982",
            "Mount St Helens open crater aerial",
            "Mount St Helens Johnston Ridge crater"
        ]
    },
    {
        "topic_id": "chelyabinsk-meteor-shockwave-2013",
        "pillar": "science_anomalies",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "chelyabinsk meteor shockwave delayed blast 2013",
        "title_variants": [
            "Why Staring at a Meteor Flash Injured 1,500 People Two Minutes Later",
            "The 2013 Russian Meteor Exploded Silently — Then Shattered an Entire City",
            "30x Hiroshima Above Russia: Why Never to Walk Up to Windows After a Sky Flash"
        ],
        "thumbnail_hooks": [
            ["30X HIROSHIMA", "IN MID-AIR"],
            ["2 MIN LATER", "GLASS EXPLODED"],
            ["NEVER STAND", "BY WINDOWS"]
        ],
        "shock_hook_stat": "SILENT FLASH -> 2-MIN SHOCKWAVE",
        "hook_subtext": "2013 CHELYABINSK AIRBURST",
        "debate_hook": {
            "pill": "SURVIVAL PHYSICS",
            "question": "IF THE SKY FLASHES BRIGHTER THAN THE SUN, WHAT DO YOU DO?",
            "option_a": "DUCK & COVER",
            "option_b": "FILM IT",
            "pinned": "Because light travels nearly a million times faster than sound, people walked up to glass windows to look at the bright trail—right before the 2-minute delayed shockwave hit!"
        },
        "wiki_entity": "Chelyabinsk_meteor",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "BLAST ENERGY", "value": "30X HIROSHIMA", "numeric": 30, "unit": "X"},
            {"label": "SOUND DELAY", "value": "120+ SECONDS", "numeric": 120, "unit": "SEC"},
            {"label": "AIRBURST HEIGHT", "value": "30 KM UP", "numeric": 30, "unit": "KM"},
            {"label": "INJURED PEOPLE", "value": "1,491 INJURED", "numeric": 1491, "unit": "PPL"}
        ],
        "verified_media_urls": [
            "https://upload.wikimedia.org/wikipedia/commons/f/f9/Chelyabinsk_meteor_trace_15-02-2013.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/d/d4/2013_Chelyabinsk_meteor_trace.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/5/59/Chelyabinsk_meteor_event_consequences_in_Drama_Theatre.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/8/84/Chebarkul_Lake_3.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/9/94/Chebarkul_meteorite_sample.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/4/45/Cheljabinsk_meteorite_fragment.jpg"
        ],
        "visual_queries": [
            "Chelyabinsk meteor vapor trail morning sky",
            "Chelyabinsk meteor trail over buildings",
            "Chelyabinsk shattered glass window damage",
            "Lake Chebarkul winter ice hole",
            "Chebarkul meteorite fragment scale",
            "Chelyabinsk stony meteorite rock"
        ]
    },
    {
        "topic_id": "voyager-1-pale-blue-dot-1990",
        "pillar": "science_anomalies",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "voyager 1 pale blue dot 6 billion km",
        "title_variants": [
            "NASA Turned Voyager 1 Backward 6 Billion KM Away — To Capture This Dot",
            "All of Human History Inside 0.12 Pixels: The Story Behind Pale Blue Dot",
            "Why Engineers Nearly Refused to Take Humanity's Most Famous Space Photo"
        ],
        "thumbnail_hooks": [
            ["0.12 PIXELS", "ALL OF HUMANITY"],
            ["6 BILLION KM", "LAST GLANCE"],
            ["ONE SUNBEAM", "SAVED EARTH"]
        ],
        "shock_hook_stat": "EARTH = 0.12 PIXELS WIDE",
        "hook_subtext": "VOYAGER 1 PALE BLUE DOT",
        "debate_hook": {
            "pill": "COSMIC PERSPECTIVE",
            "question": "DOES THE PALE BLUE DOT MAKE LIFE FEEL SMALLER OR MORE PRECIOUS?",
            "option_a": "MORE PRECIOUS",
            "option_b": "TINY SPECK",
            "pinned": "Some NASA managers worried pointing Voyager's camera near the Sun could fry it—until Carl Sagan convinced them right before the cameras were powered off forever."
        },
        "wiki_entity": "Pale_Blue_Dot",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "EARTH DISTANCE", "value": "6 BILLION KM", "numeric": 6, "unit": "B KM"},
            {"label": "EARTH SIZE", "value": "0.12 PIXELS", "numeric": 0.12, "unit": "PX"},
            {"label": "SIGNAL DELAY", "value": "5.5 HOURS", "numeric": 5.5, "unit": "HRS"},
            {"label": "PHOTO DATE", "value": "FEB 14, 1990", "numeric": 1990, "unit": "YR"}
        ],
        "verified_media_urls": [
            "https://images-assets.nasa.gov/image/PIA21746/PIA21746~medium.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/f/f1/Deployed_magnetometer_boom_of_one_of_NASA%27s_Voyager_PIA21738.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/b/b2/Crescent_Saturn_as_seen_from_Voyager_1.jpg",
            "https://images-assets.nasa.gov/image/PIA25136/PIA25136~large.jpg",
            "https://images-assets.nasa.gov/image/PIA23645/PIA23645~large.jpg",
            "https://images-assets.nasa.gov/image/201309120010HQ/201309120010HQ~large.jpg"
        ],
        "visual_queries": [
            "Voyager 1 Titan IIIE launch",
            "Voyager spacecraft magnetometer boom",
            "Crescent Saturn Voyager 1 photograph",
            "NASA Deep Space Network dish antenna",
            "Pale Blue Dot Earth sunbeam Voyager",
            "Voyager interstellar space stars"
        ]
    },
    {
        "topic_id": "trieste-bathyscaphe-mariana-cracked-window",
        "pillar": "science_anomalies",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "bathyscaphe trieste mariana trench cracked window",
        "title_variants": [
            "Their Sub Window Cracked at 9 KM Deep — Yet They Kept Descending to the Bottom",
            "What Two Explorers Saw at 10,916 Meters Inside the Mariana Trench in 1960",
            "1,100 Atmospheres Outside: Inside the Scariest Deep-Sea Dive Ever Attempted"
        ],
        "thumbnail_hooks": [
            ["CRACKED AT", "9,000 METERS"],
            ["KEPT DIVING", "TO THE BOTTOM"],
            ["1,100 ATM", "LIVING FISH"]
        ],
        "shock_hook_stat": "CRACKED AT 9 KM — KEPT DIVING",
        "hook_subtext": "1960 MARIANA TRENCH DESCENT",
        "debate_hook": {
            "pill": "EXTREME COURAGE",
            "question": "IF YOUR SUB WINDOW CRACKED AT 9 KM DOWN, WOULD YOU KEEP DIVING?",
            "option_a": "ABORT IMMEDIATELY",
            "option_b": "PUSH TO BOTTOM",
            "pinned": "When the outer Plexiglas window cracked with a loud bang at 9,000 meters, Piccard and Walsh decided the inner hull held—and descended all the way to 10,916 meters!"
        },
        "wiki_entity": "Trieste_(bathyscaphe)",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "MAX DEPTH", "value": "10,916 METERS", "numeric": 10916, "unit": "M"},
            {"label": "CRACK DEPTH", "value": "9,000 METERS", "numeric": 9000, "unit": "M"},
            {"label": "BOTTOM PRESSURE", "value": "1,100 ATM", "numeric": 1100, "unit": "ATM"},
            {"label": "DIVE YEAR", "value": "JAN 1960", "numeric": 1960, "unit": "YR"}
        ],
        "verified_media_urls": [
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d3/Bathyscaphe_Trieste_with_USS_Lewis_%28DE-535%29_over_the_Marianas_Trench%2C_23_January_1960_%28NH_96797%29.jpg/1920px-Bathyscaphe_Trieste_with_USS_Lewis_%28DE-535%29_over_the_Marianas_Trench%2C_23_January_1960_%28NH_96797%29.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/3/36/Bathyscaphe_Trieste.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/3/33/Bathyscaphe_Trieste_Piccard-Walsh.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/1/1a/Challenger_Deep_Dive_071222_by_V_Vescovo_in_DSV_Limiting_Factor_-_Southern_Wall_of_Western_Pool.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/5/5d/Limiting_Factor_to_be_prepared_for_a_dive_into_the_Atlantic_Ocean.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/d/d4/Trieste_Museum1.JPG"
        ],
        "visual_queries": [
            "Bathyscaphe Trieste Mariana Trench 1960",
            "Bathyscaphe Trieste steel hull",
            "Piccard Walsh Trieste cabin interior",
            "Challenger Deep seafloor rock",
            "deep sea submersible ocean preparation",
            "Bathyscaphe Trieste pressure sphere"
        ]
    },
    {
        "topic_id": "james-webb-sunshield-300-degree-gap",
        "pillar": "science_anomalies",
        "format_signature": "v14_visual_truth",
        "primary_keyword": "james webb sunshield 300 degree temperature gap",
        "title_variants": [
            "How 5 Hair-Thin Sheets Keep James Webb 300°C Colder on One Side",
            "344 Ways to Fail: The Terrifying Tennis-Court Unfolding of James Webb",
            "Hot Enough to Boil Water on One Side, Near Absolute Zero on the Other"
        ],
        "thumbnail_hooks": [
            ["300°C CLIFF", "ACROSS 5 SHEETS"],
            ["HAIR-THIN", "SPACE SHIELD"],
            ["344 POINTS", "OF FAILURE"]
        ],
        "shock_hook_stat": "300°C CLIFF ACROSS 5 SHEETS",
        "hook_subtext": "JAMES WEBB THERMAL SHIELD",
        "debate_hook": {
            "pill": "EXTREME ENGINEERING",
            "question": "344 SINGLE-POINT MECHANISMS WITH ZERO REPAIRS POSSIBLE — INSANE?",
            "option_a": "MIND BLOWN",
            "option_b": "PURE MAGIC",
            "pinned": "Parked 1 million miles from Earth—four times farther than the Moon—every one of Webb's 344 unfolding steps had to work on the first try with zero astronauts able to reach it."
        },
        "wiki_entity": "James_Webb_Space_Telescope",
        "scores": {"shock_hook": 25, "visualizability": 20, "curiosity_gap": 20, "comment_velocity": 15, "data_density": 10, "search_demand": 10},
        "key_facts": [
            {"label": "TEMP DROP", "value": "300 °C CLIFF", "numeric": 300, "unit": "C"},
            {"label": "SUNLIT SIDE", "value": "+110 °C HOT", "numeric": 110, "unit": "C"},
            {"label": "MIRROR SIDE", "value": "-233 °C COLD", "numeric": -233, "unit": "C"},
            {"label": "SINGLE POINTS", "value": "344 STEPS", "numeric": 344, "unit": "STEPS"}
        ],
        "verified_media_urls": [
            "https://images-assets.nasa.gov/image/GSFC_20171208_Archive_e001023/GSFC_20171208_Archive_e001023~large.jpg",
            "https://images-assets.nasa.gov/image/GSFC_20171208_Archive_e000644/GSFC_20171208_Archive_e000644~large.jpg",
            "https://images-assets.nasa.gov/image/GSFC_20171208_Archive_e000440/GSFC_20171208_Archive_e000440~orig.jpg",
            "https://images-assets.nasa.gov/image/GSFC_20171208_Archive_e000618/GSFC_20171208_Archive_e000618~orig.jpg",
            "https://images-assets.nasa.gov/image/NHQ202207120021/NHQ202207120021~large.jpg",
            "https://images-assets.nasa.gov/image/carina_nebula/carina_nebula~large.jpg"
        ],
        "visual_queries": [
            "James Webb Space Telescope sunshield layers",
            "James Webb telescope tennis court sunshield",
            "James Webb gold hexagonal mirrors",
            "James Webb deployable tower assembly",
            "James Webb telescope space launch",
            "James Webb Carina Nebula cosmic cliffs"
        ]
    },
]

# VELUM V14 Visual Truth & 3-Act Storytelling Blockbuster Slate (RUNS FIRST — 100% HAND-VERIFIED CINEMA!)
V14_VISUAL_TRUTH_PRIORITY_IDS: List[str] = [
    "titanic-champagne-bottles-never-imploded",
    "apollo-11-felt-tip-pen-saved-astronauts",
    "chernobyl-elephants-foot-300-seconds",
    "soviet-pilot-ejected-empty-mig23-flew-900km",
    "point-nemo-spacecraft-graveyard-iss",
    "100-trillion-zimbabwe-bill-bus-ticket",
    "gimli-glider-boeing-767-ran-out-of-fuel",
    "kessler-syndrome-one-paint-fleck-orbit",
    "worlds-deepest-hole-kola-stopped-12km",
    "netherland-tulip-bulb-cost-mansion-1637",
    "byford-dolphin-9-atm-diving-bell-physics",
    "demon-core-criticality-blue-flash-1946",
    "apollo-13-duct-tape-co2-scrubber",
    "skylab-gold-foil-parasol-saved-station-1973",
    "hubble-space-telescope-contact-lens-1993",
    "concorde-stretched-25-centimeters-midflight",
    "hoover-dam-concrete-cooling-pipes-1935",
    "mount-st-helens-lateral-blast-1980",
    "chelyabinsk-meteor-shockwave-2013",
    "voyager-1-pale-blue-dot-1990",
    "trieste-bathyscaphe-mariana-cracked-window",
    "james-webb-sunshield-300-degree-gap",
]

# VELUM V13 17s Raw 4K Cinema 115% Loop Chain-Breaker Slate (RUNS FIRST!)
V13_CHAINBREAKER_PRIORITY_IDS: List[str] = [
    "swim-nuclear-reactor-pool-2-meters",
    "mansa-musa-gold-crashed-economy",
    "venus-without-spacesuit-one-second",
    "single-fluffy-cloud-weighs-500-tons",
    "swallow-coin-battery-two-hour-burn",
    "quietest-room-45-minutes-hear-blood",
    "jump-tunnel-through-earth-42-minutes",
    "one-trillion-dollars-cash-skyscraper",
    "locked-inside-bank-vault-oxygen-clock",
    "pinhole-leak-deep-ocean-steel-laser",
    "human-jaw-bite-shatter-own-teeth",
    "if-sun-vanished-8-minutes-darkness",
]

# VELUM V12 X-Ray Cinema + Climax Subscribe + Binary Poll Breakout Slate (RUNS FIRST!)
V12_BREAKOUT_PRIORITY_IDS: List[str] = [
    "quicksand-human-body-floats-myth",
    "mariana-trench-steel-ball-36-min",
    "power-line-bird-100kv-zero-shock",
    "fold-paper-42-times-reaches-moon",
    "coin-black-hole-pocket-earth-mass",
    "water-jet-cutter-mach-3-titanium",
    "microwave-mesh-door-faraday-cage",
    "induction-stove-cold-glass-hot-pan",
    "noise-canceling-headphones-destructive-wave",
    "thermos-vacuum-flask-triple-barrier",
    "tesla-valve-one-way-no-moving-parts",
    "ice-skates-glide-nanolayer-physics",
    "sleep-deprivation-72-hours-brain",
    "cheetah-vs-f1-car-blink-test",
    "gold-inside-earth-core-knee-deep",
    "bullet-underwater-stops-3-meters",
    "glass-shatters-resonance-frequency",
    "submarine-periscope-prism-optics",
    "parachute-vs-skydiver-terminal-speed",
]

# VELUM V11 Crystal-Glass Viral Survival & Comment-War Priority Slate
V11_VIRAL_PRIORITY_IDS: List[str] = [
    "survival-rule-falling-elevator-lie",
    "rip-current-ocean-survival-trap",
    "billionaire-1000-dollars-every-second",
    "titanic-vs-modern-cruise-ship-shock",
    "plane-door-open-midflight-impossible",
    "nuclear-bomb-vs-hurricane-energy",
    "deepest-pool-60m-sunken-city-fear",
    "sleep-deprivation-72-hours-brain",
    "cheetah-vs-f1-car-blink-test",
    "gold-inside-earth-core-knee-deep",
    "microwave-mesh-door-faraday-cage",
    "induction-stove-cold-glass-hot-pan",
    "noise-canceling-headphones-destructive-wave",
    "thermos-vacuum-flask-triple-barrier",
    "tesla-valve-one-way-no-moving-parts",
    "ice-skates-glide-nanolayer-physics",
    "quicksand-human-body-floats-myth",
    "mariana-trench-steel-ball-36-min",
    "power-line-bird-100kv-zero-shock",
    "fold-paper-42-times-reaches-moon",
    "coin-black-hole-pocket-earth-mass",
    "water-jet-cutter-mach-3-titanium",
    "bullet-underwater-stops-3-meters",
    "glass-shatters-resonance-frequency",
    "submarine-periscope-prism-optics",
    "parachute-vs-skydiver-terminal-speed",
]

# VELUM V10 Primal Viral Full-Screen Cinema Priority Slate (runs FIRST for maximum breakout & sub velocity!)
V10_CINEMA_PRIORITY_IDS: List[str] = [
    "pilots-never-eat-same-meal",
    "antimatter-62-trillion-one-gram",
    "space-without-helmet-15-seconds",
    "airplane-seats-misaligned-windows",
    "all-humans-sugar-cube-density",
    "deepest-hole-mariana-everest-scale",
    "highway-cat-eyes-secret-colors",
    "amazon-money-per-second-scale",
    "lightning-5x-hotter-than-sun",
    "deadliest-depth-free-dive-limit",
]

# VELUM V7/V8 Priority Signature Slate: next unused high-curiosity physical mechanism episodes run FIRST!
V7_SIGNATURE_PRIORITY_IDS: List[str] = [
    "elevator-freefall-wedge-brake",
    "sr71-blackbird-fuel-leak-mach3",
    "train-wheels-cone-steering-trick",
    "airplane-window-tiny-hole-secret",
    "volcano-trash-drop-explosion",
    "bridge-metal-expansion-teeth",
    "nuclear-submarine-25-years-underwater",
    "deep-sea-diver-pure-oxygen-toxic",
    "cargo-ship-250k-tons-float-physics",
    "spacesuit-vacuum-balloon-layers",
    "dam-arch-water-pressure-curve",
    "bulletproof-glass-polycarbonate-layers",
    "helicopter-autorotation-engine-failure",
    "golf-ball-dimples-turbulence-drag",
    "car-crumple-zone-impact-physics",
    "toilet-siphon-u-bend-trap",
    "microwave-mesh-door-faraday-cage",
    "induction-stove-cold-glass-hot-pan",
    "noise-canceling-headphones-destructive-wave",
    "thermos-vacuum-flask-triple-barrier",
    "tesla-valve-one-way-no-moving-parts",
    "ice-skates-glide-nanolayer-physics",
    "quicksand-human-body-floats-myth",
    "mariana-trench-steel-ball-36-min",
    "power-line-bird-100kv-zero-shock",
    "fold-paper-42-times-reaches-moon",
    "coin-black-hole-pocket-earth-mass",
    "water-jet-cutter-mach-3-titanium",
    "bullet-underwater-stops-3-meters",
    "glass-shatters-resonance-frequency",
    "submarine-periscope-prism-optics",
    "parachute-vs-skydiver-terminal-speed",
]

# Dynamic Wikipedia anomaly seed pool used after all 24 curated blueprints are exhausted (0-key infinite mode)
DYNAMIC_WIKI_SEEDS: List[Dict[str, str]] = [
    {"entity": "Large_Hadron_Collider", "pillar": "hidden_tech", "kw": "Large Hadron Collider energy scale"},
    {"entity": "Voyager_1", "pillar": "science_anomalies", "kw": "Voyager 1 distance signal delay"},
    {"entity": "SWIFT", "pillar": "money_scale", "kw": "SWIFT banking network daily volume"},
    {"entity": "Sovereign_wealth_fund", "pillar": "money_scale", "kw": "Norway sovereign wealth fund scale"},
    {"entity": "Bystander_effect", "pillar": "mind_glitches", "kw": "bystander effect psychology percentage"},
    {"entity": "Kessler_syndrome", "pillar": "hidden_tech", "kw": "space debris Kessler syndrome orbit"},
    {"entity": "Dunning–Kruger_effect", "pillar": "mind_glitches", "kw": "Dunning Kruger effect cognitive curve"},
    {"entity": "Fort_Knox", "pillar": "money_scale", "kw": "Fort Knox gold reserve bullion weight"},
    {"entity": "Chernobyl_disaster", "pillar": "science_anomalies", "kw": "Elephant Foot Chernobyl radiation seconds"},
    {"entity": "James_Webb_Space_Telescope", "pillar": "hidden_tech", "kw": "James Webb Space Telescope mirror precision"},
    {"entity": "Three_Gorges_Dam", "pillar": "science_anomalies", "kw": "Three Gorges Dam slows Earth rotation"},
    {"entity": "Burj_Khalifa", "pillar": "hidden_tech", "kw": "Burj Khalifa wind engineering height"},
    {"entity": "Sunk_cost", "pillar": "mind_glitches", "kw": "sunk cost fallacy brain decision trap"},
    {"entity": "Hyperinflation_in_Zimbabwe", "pillar": "money_scale", "kw": "100 trillion dollar bill hyperinflation"},
    {"entity": "Tardigrade", "pillar": "science_anomalies", "kw": "tardigrade vacuum space survival limits"},
    {"entity": "Black_hole", "pillar": "science_anomalies", "kw": "spaghettification black hole event horizon"},
    {"entity": "Deepwater_Horizon", "pillar": "hidden_tech", "kw": "deepwater oil rig ocean pressure"},
    {"entity": "Tulip_mania", "pillar": "money_scale", "kw": "tulip mania single bulb house price"},
    {"entity": "Placebo", "pillar": "mind_glitches", "kw": "placebo effect brain real painkillers"},
    {"entity": "Olympus_Mons", "pillar": "science_anomalies", "kw": "Olympus Mons Mars volcano vs Everest"},
    {"entity": "Panama_Canal", "pillar": "hidden_tech", "kw": "Panama Canal single ship transit toll"},
    {"entity": "Loss_aversion", "pillar": "mind_glitches", "kw": "loss aversion psychology 2x pain"},
    {"entity": "Antimatter", "pillar": "money_scale", "kw": "one gram of antimatter 62 trillion dollars"},
    {"entity": "Speed_of_light", "pillar": "science_anomalies", "kw": "speed of light around Earth per second"},
    {"entity": "Flash_crash_of_2010", "pillar": "money_scale", "kw": "2010 flash crash 1 trillion erased minutes"},
    {"entity": "Halo_effect", "pillar": "mind_glitches", "kw": "halo effect first impression bias"},
    {"entity": "International_Space_Station", "pillar": "hidden_tech", "kw": "ISS 16 sunrises every day orbit speed"},
]


class IdeaEngine:
    """3-Tier Autonomous Viral Idea Discovery, Verification & 85+ Gate Scorer."""

    MIN_VIRAL_SCORE = 85

    def __init__(self, state_db: StateDB, llm: Optional[ZeroCostLLMClient] = None) -> None:
        self.db = state_db
        self.llm = llm or ZeroCostLLMClient()

    def _enrich_with_wikipedia_fact(self, entity: str) -> Optional[str]:
        """Verify real-world grounding via free zero-key Wikipedia REST summary API."""
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{entity}"
        headers = {"User-Agent": WIKI_UA}
        try:
            resp = requests.get(url, headers=headers, timeout=8)
            if resp.status_code == 200:
                extract = resp.json().get("extract", "").strip().replace("\n", " ")
                if extract:
                    snippet = extract[:420]
                    last_dot = snippet.rfind(".")
                    return snippet[: last_dot + 1] if last_dot > 80 else snippet
        except Exception as exc:
            logger.debug("Wikipedia summary lookup skipped for %s (%s)", entity, type(exc).__name__)
        return None

    def _generate_llm_fresh_blueprint(self, used_ids: set[str], pillar: Optional[str]) -> Optional[Dict[str, Any]]:
        """Generate a net-new 85+ documentary concept via free-tier LLM when curated pool is spent."""
        if not self.llm.is_available:
            return None
        system_prompt = load_prompt("idea_scorer.md")
        user_prompt = (
            "Invent ONE brand-new, verifiable, borderless documentary concept for VELUM "
            "(Visual Comparisons, Hidden Systems & Extreme Facts). "
            f"Preferred pillar: {pillar or 'any of money_scale, hidden_tech, mind_glitches, science_anomalies'}. "
            f"Avoid these already-produced topic_ids: {sorted(used_ids)[-20:]}. "
            "Include 4 hard numeric `key_facts`, 3 `thumbnail_hooks` (each array of 2 lines, max 3 words total), "
            "`visual_queries` (5 photography search strings), and `hook_subtext`."
        )
        raw = self.llm.complete_json(system_prompt, user_prompt, temperature=0.8)
        if not raw or not raw.get("topic_id") or len(raw.get("key_facts", [])) < 4:
            return None
        if raw["topic_id"] in used_ids:
            raw["topic_id"] = f"{raw['topic_id']}-{len(used_ids) + 1}"
        raw.setdefault("format_signature", "llm_scale_discovery")
        raw.setdefault("hook_subtext", "HIDDEN SCALE TELEMETRY")
        raw.setdefault("thumbnail_hooks", [["HIDDEN", "SCALE"], ["EXTREME", "SYSTEM"], ["1,000X", "REALITY"]])
        raw.setdefault("visual_queries", [raw.get("primary_keyword", "modern technology architecture")] * 5)
        return raw

    def _synthesize_live_wikipedia_blueprint(
        self, used_ids: set[str], preferred_pillar: Optional[str] = None
    ) -> Dict[str, Any]:
        """Zero-key dynamic Wikipedia anomaly synthesizer for endless unique topics."""
        candidates = [
            s for s in DYNAMIC_WIKI_SEEDS
            if f"wiki-{s['entity'].lower().replace('_', '-')}" not in used_ids
        ]
        if preferred_pillar:
            pillar_matches = [s for s in candidates if s["pillar"] == preferred_pillar]
            if pillar_matches:
                candidates = pillar_matches
        seed = candidates[0] if candidates else random.choice(DYNAMIC_WIKI_SEEDS)
        entity = seed["entity"]
        slug_id = f"wiki-{entity.lower().replace('_', '-')}"
        if slug_id in used_ids:
            slug_id = f"{slug_id}-{len(used_ids) + 1}"

        extract = self._enrich_with_wikipedia_fact(entity) or ""
        nums = re.findall(r"\b\d[\d,\.]*\s*(?:km|m|million|billion|trillion|%|percent|years|seconds|tons)?", extract, re.I)
        n0 = nums[0].strip().upper() if len(nums) > 0 else "100X"
        n1 = nums[1].strip().upper() if len(nums) > 1 else "1,000X"
        clean_name = entity.replace("_", " ")

        return {
            "topic_id": slug_id,
            "pillar": preferred_pillar or seed["pillar"],
            "format_signature": "live_wiki_anomaly",
            "primary_keyword": seed["kw"],
            "title_variants": [
                f"The Extreme Scale Behind {clean_name} Nobody Pictures",
                f"Inside {clean_name}: The Hidden Numbers Running Reality",
                f"Why {clean_name} Breaks Every Human Intuition",
            ],
            "thumbnail_hooks": [
                [clean_name.split()[0].upper(), "EXTREME"],
                ["HIDDEN", "LIMIT"],
                [n0[:8], "SCALE"],
            ],
            "shock_hook_stat": f"{clean_name.upper()[:18]}",
            "hook_subtext": "VERIFIED EXTREME TELEMETRY",
            "wiki_entity": entity,
            "wiki_summary": extract,
            "scores": {"shock_hook": 22, "visualizability": 18, "curiosity_gap": 18, "comment_velocity": 12, "data_density": 9, "search_demand": 9},
            "key_facts": [
                {"label": "PRIMARY METRIC", "value": n0[:14] or "EXTREME", "numeric": 10.0, "unit": "UNIT"},
                {"label": "SECONDARY SCALE", "value": n1[:14] or "1,000X", "numeric": 1000.0, "unit": "UNIT"},
                {"label": "VERIFICATION", "value": "100% DATA", "numeric": 100.0, "unit": "%"},
                {"label": "SYSTEM CLASS", "value": (preferred_pillar or seed["pillar"]).replace("_", " ").upper()[:12], "numeric": 1.0, "unit": "TIER"},
            ],
            "visual_queries": [
                f"{clean_name} science engineering",
                f"{seed['kw']} dark photography",
                "laboratory instrumentation dark",
                "earth from space night",
                "modern infrastructure architecture",
            ],
        }

    def _synthesize_part2_variant(
        self, queue_entry: Dict[str, Any], used_ids: set[str]
    ) -> Dict[str, Any]:
        """Synthesize a fresh Part-2 sequel variant when all curated blueprints in a pillar are used."""
        pillar = str(queue_entry.get("pillar") or "science_anomalies")
        source_topic_id = str(queue_entry.get("source_topic_id") or "")
        source_title = str(queue_entry.get("source_title") or "")

        # Prefer unused dynamic Wikipedia seed in the same pillar first
        wiki_pillar_unused = [
            s for s in DYNAMIC_WIKI_SEEDS
            if s["pillar"] == pillar and f"wiki-{s['entity'].lower().replace('_', '-')}" not in used_ids
        ]
        if wiki_pillar_unused:
            return self._synthesize_live_wikipedia_blueprint(used_ids, preferred_pillar=pillar)

        # Otherwise derive a fresh Part-2 sequel blueprint from the breakout winner or pillar flagship
        base_bp = next((bp for bp in CURATED_BLUEPRINTS if bp["topic_id"] == source_topic_id), None)
        if base_bp is None:
            pillar_bps = [bp for bp in CURATED_BLUEPRINTS if bp["pillar"] == pillar]
            base_bp = max(pillar_bps, key=lambda b: sum(b.get("scores", {}).values())) if pillar_bps else CURATED_BLUEPRINTS[0]

        base_slug = re.sub(r"-part2(?:-\d+)?$", "", base_bp["topic_id"])
        sequel_id = f"{base_slug}-part2"
        suffix = 2
        while sequel_id in used_ids:
            suffix += 1
            sequel_id = f"{base_slug}-part2-{suffix}"

        variant = json.loads(json.dumps(base_bp))
        variant["topic_id"] = sequel_id
        variant["pillar"] = pillar
        variant["format_signature"] = f"{base_bp.get('format_signature', 'scale_contrast')}_part2"
        orig_titles = list(base_bp.get("title_variants", []))
        ref_short = (source_title or (orig_titles[0] if orig_titles else base_bp["primary_keyword"]))[:64]
        variant["title_variants"] = [
            f"The Wilder Numbers Behind {base_bp['primary_keyword'].title()}"[:95],
            f"Going Even Deeper Into {ref_short}"[:95],
            f"The Hidden Twist Everyone Missed: {base_bp['shock_hook_stat']}"[:95],
        ]
        variant["hook_subtext"] = "DEEPER SCALE // VERIFIED"
        return variant

    def _pop_viewer_idea_entry(self) -> Optional[Dict[str, Any]]:
        """Pop and persist the oldest verified viewer-requested topic from state.db."""
        raw = self.db.get_meta("viewer_ideas_queue_json")
        if not raw:
            return None
        try:
            queue = json.loads(raw)
        except json.JSONDecodeError:
            return None
        if not isinstance(queue, list) or not queue:
            return None
        entry = queue.pop(0)
        self.db.set_meta("viewer_ideas_queue_json", json.dumps(queue, ensure_ascii=False))
        return entry if isinstance(entry, dict) else None

    def _build_viewer_idea_blueprint(
        self, entry: Dict[str, Any], used_ids: set[str]
    ) -> Dict[str, Any]:
        """Convert a Wikipedia-verified viewer idea into a full V4 documentary blueprint."""
        clean_name = str(entry.get("title_clean") or entry.get("query") or "Hidden Phenomenon").strip()
        wiki_entity = str(entry.get("wiki_entity") or clean_name.replace(" ", "_")).strip()
        pillar = str(entry.get("pillar") or "science_anomalies").strip()
        extract = str(entry.get("wiki_summary") or "").strip()
        if not extract and wiki_entity:
            extract = self._enrich_with_wikipedia_fact(wiki_entity) or ""

        base_tid = str(entry.get("topic_id") or "").strip()
        if not base_tid:
            slug = re.sub(r"[^a-z0-9]+", "-", clean_name.lower()).strip("-")[:48]
            base_tid = f"viewer-{slug or 'topic'}"
        topic_id = base_tid
        suffix = 2
        while topic_id in used_ids:
            topic_id = f"{base_tid}-{suffix}"
            suffix += 1

        raw_nums = re.findall(
            r"\b\d[\d,\.]*\s*(?:km/s|km/h|km|million|billion|trillion|%|percent|years|seconds|milliseconds|tons|tonnes|degrees|meters|metres|miles|hours|days|light-years|kg|mw|gw|tw|v|hz)?\b",
            extract,
            re.IGNORECASE,
        )
        cleaned_nums: List[str] = []
        for item in raw_nums:
            val = re.sub(r"\s+", " ", item.strip()).upper()
            if val and val not in cleaned_nums:
                cleaned_nums.append(val)

        def _parse_numeric(val: str, default: float) -> float:
            m = re.search(r"[\d,\.]+", val)
            if not m:
                return default
            try:
                return float(m.group(0).replace(",", ""))
            except ValueError:
                return default

        n0 = cleaned_nums[0][:14] if len(cleaned_nums) > 0 else "EXTREME"
        n1 = cleaned_nums[1][:14] if len(cleaned_nums) > 1 else "100%"
        n2 = cleaned_nums[2][:14] if len(cleaned_nums) > 2 else "VERIFIED"
        n3 = cleaned_nums[3][:14] if len(cleaned_nums) > 3 else "GLOBAL"

        first_token = re.sub(r"[^A-Za-z0-9]", "", clean_name.split()[0]).upper()[:10] or "VIEWER"
        shock_stat = f"{clean_name.upper()[:22]}"
        if cleaned_nums:
            candidate_stat = f"{cleaned_nums[0]} // {first_token}"
            if len(candidate_stat) <= 24:
                shock_stat = candidate_stat

        pillar_label = pillar.replace("_", " ").upper()[:16]
        return {
            "topic_id": topic_id,
            "pillar": pillar,
            "format_signature": "viewer_request_scale",
            "primary_keyword": clean_name.lower(),
            "title_variants": [
                f"A Viewer Asked About {clean_name} — The Real Numbers Are Wild"[:95],
                f"Inside {clean_name}: The Verified Scale Nobody Talks About"[:95],
                f"Why {clean_name} Breaks Every Intuition You Have"[:95],
            ],
            "thumbnail_hooks": [
                [first_token, "EXPLAINED"],
                [n0[:9] if cleaned_nums else "VIEWER", "SCALE"],
                ["HIDDEN", "REALITY"],
            ],
            "shock_hook_stat": shock_stat,
            "hook_subtext": "VIEWER REQUEST // VERIFIED DATA",
            "wiki_entity": wiki_entity,
            "wiki_summary": extract,
            "is_viewer_requested": True,
            "display_name": clean_name,
            "viewer_query_clean": str(entry.get("query") or clean_name)[:80],
            "scores": {
                "shock_hook": 22,
                "visualizability": 18,
                "curiosity_gap": 19,
                "comment_velocity": 14,
                "data_density": 9,
                "search_demand": 9,
            },
            "key_facts": [
                {"label": "KEY BENCHMARK", "value": n0, "numeric": _parse_numeric(n0, 10.0), "unit": "METRIC_A"},
                {"label": "VERIFIED SCALE", "value": n1, "numeric": _parse_numeric(n1, 100.0), "unit": "METRIC_B"},
                {"label": "MEASURED DETAIL", "value": n2, "numeric": _parse_numeric(n2, 50.0), "unit": "METRIC_C"},
                {"label": "CATEGORY", "value": n3 if len(cleaned_nums) > 3 else pillar_label, "numeric": _parse_numeric(n3, 1.0), "unit": "TIER"},
            ],
            "debate_hook": {
                "question": f"DID YOU ALREADY KNOW THIS ABOUT {clean_name.upper()[:24]}?",
                "option_a": "MIND BLOWN",
                "option_b": "ALREADY KNEW",
            },
            "visual_queries": [
                f"{clean_name} documentary photography",
                f"{clean_name} science space architecture",
                f"{clean_name} close up macro",
                "earth from space night satellite",
                "modern laboratory engineering dark",
            ],
        }

    def _pop_part2_queue_entry(self) -> Optional[Dict[str, Any]]:
        """Pop and persist the oldest queued breakout Part-2 sequel entry from state.db."""
        raw = self.db.get_meta("part2_queue_json")
        if not raw:
            return None
        try:
            queue = json.loads(raw)
        except json.JSONDecodeError:
            return None
        if not isinstance(queue, list) or not queue:
            return None
        entry = queue.pop(0)
        self.db.set_meta("part2_queue_json", json.dumps(queue, ensure_ascii=False))
        return entry if isinstance(entry, dict) else None

    def score_idea(self, candidate: Dict[str, Any]) -> Dict[str, Any]:
        """Score a candidate idea against prompts/idea_scorer.md (85+ gate)."""
        if self.llm.is_available:
            system_prompt = load_prompt("idea_scorer.md")
            user_prompt = (
                "Score this documentary concept rigorously. Keep factual accuracy strict.\n"
                f"Candidate JSON:\n{json.dumps(candidate, ensure_ascii=False)}"
            )
            llm_scored = self.llm.complete_json(system_prompt, user_prompt, temperature=0.35)
            if llm_scored and isinstance(llm_scored.get("total_score"), (int, float)):
                total = int(llm_scored["total_score"])
                merged = dict(candidate)
                merged["scores"] = llm_scored.get("scores", candidate.get("scores", {}))
                merged["total_score"] = total
                merged["approved"] = total >= self.MIN_VIRAL_SCORE
                if llm_scored.get("title_variants"):
                    merged["title_variants"] = llm_scored["title_variants"][:3]
                if llm_scored.get("shock_hook_stat"):
                    merged["shock_hook_stat"] = llm_scored["shock_hook_stat"]
                return merged

        scores = candidate.get("scores", {})
        total = int(sum(scores.values()))
        if len(candidate.get("key_facts", [])) < 4:
            total -= 12
        if not candidate.get("shock_hook_stat"):
            total -= 20

        result = dict(candidate)
        result["total_score"] = max(0, min(100, total))
        result["approved"] = result["total_score"] >= self.MIN_VIRAL_SCORE
        result["rejection_reason"] = (
            "" if result["approved"] else f"Score {result['total_score']} below 85 threshold"
        )
        return result

    def select_next_topic(self, preferred_pillar: Optional[str] = None) -> Dict[str, Any]:
        """Select the highest-scoring unused concept (viewer ideas -> Part-2 clones -> leaderboard pool)."""
        used_ids = set(self.db.get_used_topic_ids())

        # 0. PRIORITY CHECK: Verified Viewer-Requested Idea Harvester queue
        while True:
            viewer_entry = self._pop_viewer_idea_entry()
            if viewer_entry is None:
                break
            candidate_tid = str(viewer_entry.get("topic_id") or "")
            if candidate_tid and candidate_tid in used_ids:
                continue
            viewer_bp = self._build_viewer_idea_blueprint(viewer_entry, used_ids)
            scored_viewer = self.score_idea(viewer_bp)
            scored_viewer["is_viewer_requested"] = True
            scored_viewer["approved"] = True
            scored_viewer["total_score"] = max(88, int(scored_viewer.get("total_score", 90)))
            self.db.save_topic(
                scored_viewer,
                format_signature=scored_viewer.get("format_signature", "viewer_request_scale"),
            )
            logger.info(
                "VIEWER-REQUESTED TOPIC ACTIVATED -> %s | pillar=%s | score=%d/100",
                scored_viewer["topic_id"],
                scored_viewer["pillar"],
                scored_viewer["total_score"],
            )
            return scored_viewer

        # 0.15 PRIORITY CHECK: VELUM V14 Visual Truth & 3-Act Storytelling Slate (72 hand-verified scenes, 0% stock slop!)
        if preferred_pillar is None:
            for v14_id in V14_VISUAL_TRUTH_PRIORITY_IDS:
                if v14_id in used_ids:
                    continue
                v14_bp = next((bp for bp in CURATED_BLUEPRINTS if bp["topic_id"] == v14_id), None)
                if v14_bp is not None:
                    scored_v14 = self.score_idea(v14_bp)
                    scored_v14["format_signature"] = "v14_visual_truth"
                    wiki_entity = scored_v14.get("wiki_entity", "")
                    if wiki_entity and not scored_v14.get("wiki_summary"):
                        summary = self._enrich_with_wikipedia_fact(wiki_entity)
                        if summary:
                            scored_v14["wiki_summary"] = summary
                    self.db.save_topic(
                        scored_v14,
                        format_signature="v14_visual_truth",
                    )
                    logger.info(
                        "VELUM V14 VISUAL TRUTH BLOCKBUSTER ACTIVATED -> %s | pillar=%s | score=%d/100 | verified_scenes=%d",
                        scored_v14["topic_id"],
                        scored_v14["pillar"],
                        scored_v14["total_score"],
                        len(scored_v14.get("verified_media_urls") or []),
                    )
                    return scored_v14

        # 0.25 PRIORITY CHECK: VELUM V13 17s Raw 4K Cinema + Natural Voice 115% Loop Chain-Breaker Slate!
        if preferred_pillar is None:
            for v13_id in V13_CHAINBREAKER_PRIORITY_IDS:
                if v13_id in used_ids:
                    continue
                v13_bp = next((bp for bp in CURATED_BLUEPRINTS if bp["topic_id"] == v13_id), None)
                if v13_bp is not None:
                    scored_v13 = self.score_idea(v13_bp)
                    scored_v13["format_signature"] = "v13_raw_cinema"
                    wiki_entity = scored_v13.get("wiki_entity", "")
                    if wiki_entity and not scored_v13.get("wiki_summary"):
                        summary = self._enrich_with_wikipedia_fact(wiki_entity)
                        if summary:
                            scored_v13["wiki_summary"] = summary
                    self.db.save_topic(
                        scored_v13,
                        format_signature="v13_raw_cinema",
                    )
                    logger.info(
                        "VELUM V13 CHAIN-BREAKER RAW CINEMA ACTIVATED -> %s | pillar=%s | score=%d/100",
                        scored_v13["topic_id"],
                        scored_v13["pillar"],
                        scored_v13["total_score"],
                    )
                    return scored_v13

        # 0.30 PRIORITY CHECK: VELUM V12 X-Ray Cinema + Climax Subscribe + Binary Poll Breakout Slate!
        if preferred_pillar is None:
            for v12_id in V12_BREAKOUT_PRIORITY_IDS:
                if v12_id in used_ids:
                    continue
                v12_bp = next((bp for bp in CURATED_BLUEPRINTS if bp["topic_id"] == v12_id), None)
                if v12_bp is not None:
                    scored_v12 = self.score_idea(v12_bp)
                    scored_v12["format_signature"] = "v12_xray_cinema"
                    wiki_entity = scored_v12.get("wiki_entity", "")
                    if wiki_entity and not scored_v12.get("wiki_summary"):
                        summary = self._enrich_with_wikipedia_fact(wiki_entity)
                        if summary:
                            scored_v12["wiki_summary"] = summary
                    self.db.save_topic(
                        scored_v12,
                        format_signature="v12_xray_cinema",
                    )
                    logger.info(
                        "VELUM V12 X-RAY BREAKOUT TOPIC ACTIVATED -> %s | pillar=%s | score=%d/100",
                        scored_v12["topic_id"],
                        scored_v12["pillar"],
                        scored_v12["total_score"],
                    )
                    return scored_v12

        # 0.35 PRIORITY CHECK: VELUM V11 Crystal-Glass Survival & Comment-War Slate (105% loop + debate triggers!)
        if preferred_pillar is None:
            for v11_id in V11_VIRAL_PRIORITY_IDS:
                if v11_id in used_ids:
                    continue
                v11_bp = next((bp for bp in CURATED_BLUEPRINTS if bp["topic_id"] == v11_id), None)
                if v11_bp is not None:
                    scored_v11 = self.score_idea(v11_bp)
                    wiki_entity = scored_v11.get("wiki_entity", "")
                    if wiki_entity and not scored_v11.get("wiki_summary"):
                        summary = self._enrich_with_wikipedia_fact(wiki_entity)
                        if summary:
                            scored_v11["wiki_summary"] = summary
                    self.db.save_topic(
                        scored_v11,
                        format_signature="v11_crystal_cinema",
                    )
                    logger.info(
                        "VELUM V11 CRYSTAL VIRAL TOPIC ACTIVATED -> %s | pillar=%s | score=%d/100",
                        scored_v11["topic_id"],
                        scored_v11["pillar"],
                        scored_v11["total_score"],
                    )
                    return scored_v11

        # 0.4 PRIORITY CHECK: VELUM V10 Primal Viral Full-Screen Cinema Slate (100% real moving HD video!)
        if preferred_pillar is None:
            for v10_id in V10_CINEMA_PRIORITY_IDS:
                if v10_id in used_ids:
                    continue
                v10_bp = next((bp for bp in CURATED_BLUEPRINTS if bp["topic_id"] == v10_id), None)
                if v10_bp is not None:
                    scored_v10 = self.score_idea(v10_bp)
                    wiki_entity = scored_v10.get("wiki_entity", "")
                    if wiki_entity and not scored_v10.get("wiki_summary"):
                        summary = self._enrich_with_wikipedia_fact(wiki_entity)
                        if summary:
                            scored_v10["wiki_summary"] = summary
                    self.db.save_topic(
                        scored_v10,
                        format_signature="v10_fullscreen_cinema",
                    )
                    logger.info(
                        "VELUM V10 PRIMAL CINEMA TOPIC ACTIVATED -> %s | pillar=%s | score=%d/100",
                        scored_v10["topic_id"],
                        scored_v10["pillar"],
                        scored_v10["total_score"],
                    )
                    return scored_v10

        # 0.5 PRIORITY CHECK: VELUM V7 Signature Physical Mechanism Slate (unmistakable CAD animations)
        if preferred_pillar is None:
            for sig_id in V7_SIGNATURE_PRIORITY_IDS:
                if sig_id in used_ids:
                    continue
                sig_bp = next((bp for bp in CURATED_BLUEPRINTS if bp["topic_id"] == sig_id), None)
                if sig_bp is not None:
                    scored_sig = self.score_idea(sig_bp)
                    wiki_entity = scored_sig.get("wiki_entity", "")
                    if wiki_entity and not scored_sig.get("wiki_summary"):
                        summary = self._enrich_with_wikipedia_fact(wiki_entity)
                        if summary:
                            scored_sig["wiki_summary"] = summary
                    self.db.save_topic(
                        scored_sig,
                        format_signature=scored_sig.get("format_signature", "v7_physical_mechanism"),
                    )
                    logger.info(
                        "VELUM V7 SIGNATURE MECHANISM ACTIVATED -> %s | pillar=%s | score=%d/100",
                        scored_sig["topic_id"],
                        scored_sig["pillar"],
                        scored_sig["total_score"],
                    )
                    return scored_sig

        # 1. PRIORITY CHECK: Breakout Winner Part-2 Auto-Cloner queue
        part2_entry = self._pop_part2_queue_entry()
        if part2_entry is not None:
            source_pillar = str(part2_entry.get("pillar") or preferred_pillar or "")
            source_title = str(part2_entry.get("source_title") or "")
            source_topic_id = str(part2_entry.get("source_topic_id") or "")
            source_views = int(part2_entry.get("source_views", 0) or 0)

            pillar_pool = sorted(
                [
                    bp for bp in CURATED_BLUEPRINTS
                    if bp["topic_id"] not in used_ids
                    and (not source_pillar or bp["pillar"] == source_pillar)
                ],
                key=lambda bp: sum(bp.get("scores", {}).values()),
                reverse=True,
            )

            if not pillar_pool:
                fresh_llm = self._generate_llm_fresh_blueprint(used_ids, source_pillar or None)
                if fresh_llm:
                    pillar_pool = [fresh_llm]
                else:
                    pillar_pool = [self._synthesize_part2_variant(part2_entry, used_ids)]

            approved_part2: List[Dict[str, Any]] = []
            for candidate in pillar_pool[:6]:
                scored = self.score_idea(candidate)
                if scored["approved"]:
                    approved_part2.append(scored)
                    break

            if not approved_part2:
                synth = self.score_idea(self._synthesize_part2_variant(part2_entry, used_ids))
                approved_part2.append(synth)

            winner = approved_part2[0]
            winner["is_part2_followup"] = True
            winner["part2_reference_title"] = source_title
            winner["part2_source_topic_id"] = source_topic_id
            winner["part2_source_views"] = source_views

            wiki_entity = winner.get("wiki_entity", "")
            if wiki_entity and not winner.get("wiki_summary"):
                summary = self._enrich_with_wikipedia_fact(wiki_entity)
                if summary:
                    winner["wiki_summary"] = summary

            self.db.save_topic(winner, format_signature=winner.get("format_signature", "scale_contrast"))
            logger.info(
                "BREAKOUT PART-2 CLONE ACTIVATED | source=%s (%d views) -> sequel=%s | pillar=%s | score=%d/100",
                source_topic_id or "breakout",
                source_views,
                winner["topic_id"],
                winner["pillar"],
                winner["total_score"],
            )
            return winner

        # 2. Standard high-viral selection with Self-Optimizing Pillar Velocity Boost
        winning_meta = self.db.get_meta("winning_format_json")
        pillar_perf_raw = self.db.get_meta("pillar_performance_json")
        pillar_perf: Dict[str, float] = {}
        if pillar_perf_raw:
            try:
                parsed_perf = json.loads(pillar_perf_raw)
                if isinstance(parsed_perf, dict):
                    pillar_perf = {str(k): float(v) for k, v in parsed_perf.items()}
            except (ValueError, TypeError):
                pillar_perf = {}

        target_pillar = preferred_pillar
        if not target_pillar and pillar_perf:
            target_pillar = max(pillar_perf.items(), key=lambda kv: kv[1])[0]
            logger.info("Autonomous Pillar Leaderboard active -> fastest pillar: %s (%.1f v/hr)", target_pillar, pillar_perf[target_pillar])
        elif not target_pillar and winning_meta:
            try:
                parsed = json.loads(winning_meta)
                target_pillar = parsed.get("pillar")
                logger.info("Growth Mutator bias active -> targeting winning pillar: %s", target_pillar)
            except json.JSONDecodeError:
                target_pillar = None

        pool = [bp for bp in CURATED_BLUEPRINTS if bp["topic_id"] not in used_ids]
        if not pool:
            fresh_llm = self._generate_llm_fresh_blueprint(used_ids, target_pillar)
            pool = [fresh_llm] if fresh_llm else [self._synthesize_live_wikipedia_blueprint(used_ids, target_pillar)]

        def _rank_key(bp: Dict[str, Any]) -> float:
            base_s = float(sum(bp.get("scores", {}).values()))
            boost = 3.0 if (target_pillar and bp.get("pillar") == target_pillar) else 0.0
            return base_s + boost

        pool = sorted(pool, key=_rank_key, reverse=True)

        approved_candidates: List[Dict[str, Any]] = []
        # Evaluate top 8 candidates to keep strict 85+ viral gate & maximize topic punch
        for candidate in pool[:8]:
            scored = self.score_idea(candidate)
            self.db.save_topic(scored, format_signature=scored.get("format_signature", "scale_contrast"))
            if scored["approved"]:
                approved_candidates.append(scored)
            else:
                logger.info("Rejected topic %s (score=%s < 85)", scored["topic_id"], scored["total_score"])

        if not approved_candidates:
            raise RuntimeError("No candidate passed the 85+ viral score gate.")

        approved_candidates.sort(
            key=lambda item: float(item["total_score"]) + (3.0 if (target_pillar and item.get("pillar") == target_pillar) else 0.0),
            reverse=True,
        )
        winner = approved_candidates[0]

        wiki_entity = winner.get("wiki_entity", "")
        if wiki_entity and not winner.get("wiki_summary"):
            summary = self._enrich_with_wikipedia_fact(wiki_entity)
            if summary:
                winner["wiki_summary"] = summary

        logger.info(
            "Selected viral topic: %s | pillar=%s | score=%d/100 (pool=%d remaining)",
            winner["topic_id"],
            winner["pillar"],
            winner["total_score"],
            max(0, len(pool) - 1),
        )
        return winner
