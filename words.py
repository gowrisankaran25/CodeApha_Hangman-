"""Word bank, categories, difficulties, and word selection helpers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import hashlib
import random


CATEGORIES: tuple[str, ...] = (
    "Animals",
    "Technology",
    "Sports",
    "Countries",
    "Science",
    "Movies",
)

DIFFICULTIES: tuple[str, ...] = ("Easy", "Medium", "Hard")
GAME_MODES: tuple[str, ...] = ("Easy", "Medium", "Hard", "Challenge")


@dataclass(frozen=True)
class WordEntry:
    """Represents a single Hangman word with metadata and hint clue."""

    word: str
    category: str
    difficulty: str
    description: str


WORD_BANK: tuple[WordEntry, ...] = (
    # ---------------- ANIMALS ----------------
    WordEntry("TIGER", "Animals", "Easy", "A large striped wild cat native to Asia."),
    WordEntry("DOLPHIN", "Animals", "Easy", "An intelligent marine mammal known for clicking sounds and leaps."),
    WordEntry("ELEPHANT", "Animals", "Easy", "The largest land mammal, famous for its long trunk and tusks."),
    WordEntry("GIRAFFE", "Animals", "Easy", "The tallest living terrestrial animal with a very long neck."),
    WordEntry("PENGUIN", "Animals", "Easy", "A flightless black-and-white bird adapted for icy waters."),
    WordEntry("KANGAROO", "Animals", "Medium", "An Australian marsupial that travels by hopping on strong hind legs."),
    WordEntry("CHEETAH", "Animals", "Medium", "The fastest land animal, capable of explosive short sprints."),
    WordEntry("OCTOPUS", "Animals", "Medium", "A clever sea creature with eight flexible arms and three hearts."),
    WordEntry("PANTHER", "Animals", "Medium", "A sleek, dark-coated big cat known for stealthy night hunting."),
    WordEntry("FLAMINGO", "Animals", "Medium", "A tall wading bird famous for pink feathers and standing on one leg."),
    WordEntry("CHAMELEON", "Animals", "Hard", "A tree-dwelling reptile famous for shifting its skin color."),
    WordEntry("PLATYPUS", "Animals", "Hard", "An egg-laying mammal with a duck-like bill native to eastern Australia."),
    WordEntry("PORCUPINE", "Animals", "Hard", "A rodent covered in sharp defensive quills."),
    WordEntry("RHINOCEROS", "Animals", "Hard", "A massive horned herbivore with thick, armored skin."),
    WordEntry("HEDGEHOG", "Animals", "Hard", "A small nocturnal mammal covered in spines that rolls into a ball."),
    # ---------------- TECHNOLOGY ----------------
    WordEntry("PYTHON", "Technology", "Easy", "This is a popular high-level programming language."),
    WordEntry("COMPUTER", "Technology", "Easy", "An electronic machine that processes data according to instructions."),
    WordEntry("INTERNET", "Technology", "Easy", "The global network connecting billions of digital devices."),
    WordEntry("KEYBOARD", "Technology", "Easy", "An input device with keys used to type text and commands."),
    WordEntry("BROWSER", "Technology", "Easy", "Software used to access and view websites on the web."),
    WordEntry("DATABASE", "Technology", "Medium", "An organized collection of structured data stored electronically."),
    WordEntry("SOFTWARE", "Technology", "Medium", "Programs and operating instructions that run on hardware."),
    WordEntry("FIREWALL", "Technology", "Medium", "A security barrier that monitors and filters network traffic."),
    WordEntry("TERMINAL", "Technology", "Medium", "A text-based interface used to enter system commands."),
    WordEntry("COMPILER", "Technology", "Medium", "A tool that translates source code into machine-executable instructions."),
    WordEntry("ALGORITHM", "Technology", "Hard", "A step-by-step procedure for solving a computational problem."),
    WordEntry("ENCRYPTION", "Technology", "Hard", "The process of scrambling readable data into secure ciphertext."),
    WordEntry("BLOCKCHAIN", "Technology", "Hard", "A decentralized digital ledger made of linked, tamper-resistant blocks."),
    WordEntry("KUBERNETES", "Technology", "Hard", "An open-source system for automating containerized application deployment."),
    WordEntry("MICROCHIP", "Technology", "Hard", "A tiny silicon wafer containing millions of microscopic circuits."),
    # ---------------- SPORTS ----------------
    WordEntry("CRICKET", "Sports", "Easy", "A bat-and-ball team sport played with wickets on a central pitch."),
    WordEntry("FOOTBALL", "Sports", "Easy", "The world's most popular team sport played by kicking a ball toward a goal."),
    WordEntry("TENNIS", "Sports", "Easy", "A racket sport played across a net on grass, clay, or hard courts."),
    WordEntry("HOCKEY", "Sports", "Easy", "A fast-paced game where players use curved sticks to hit a ball or puck."),
    WordEntry("BOXING", "Sports", "Easy", "A combat sport in which two competitors throw punches wearing padded gloves."),
    WordEntry("BASEBALL", "Sports", "Medium", "A bat-and-ball game featuring four bases arranged in a diamond."),
    WordEntry("ARCHERY", "Sports", "Medium", "The skill of shooting arrows from a bow at a target."),
    WordEntry("SWIMMING", "Sports", "Medium", "A timed aquatic race performed across pool lanes using strokes like freestyle."),
    WordEntry("CYCLING", "Sports", "Medium", "Competitive racing on two-wheeled pedal-driven vehicles."),
    WordEntry("MARATHON", "Sports", "Medium", "A grueling long-distance running race spanning just over forty-two kilometers."),
    WordEntry("BADMINTON", "Sports", "Hard", "A racket game played by hitting a feathered shuttlecock over a high net."),
    WordEntry("GYMNASTICS", "Sports", "Hard", "An athletic discipline combining strength, balance, flexibility, and acrobatics."),
    WordEntry("WRESTLING", "Sports", "Hard", "A grappling combat sport where opponents aim to pin each other."),
    WordEntry("TRIATHLON", "Sports", "Hard", "An endurance race combining swimming, biking, and running in sequence."),
    WordEntry("EQUESTRIAN", "Sports", "Hard", "Competitive riding events performed in partnership with horses."),
    # ---------------- COUNTRIES ----------------
    WordEntry("INDIA", "Countries", "Easy", "The South Asian nation home to the Taj Mahal and the Himalayas."),
    WordEntry("JAPAN", "Countries", "Easy", "An East Asian island nation known as the Land of the Rising Sun."),
    WordEntry("GERMANY", "Countries", "Easy", "A central European country famous for engineering, Berlin, and the Black Forest."),
    WordEntry("BRAZIL", "Countries", "Easy", "South America's largest nation, home to the Amazon rainforest."),
    WordEntry("CANADA", "Countries", "Easy", "The northernmost country in North America, symbolized by a maple leaf."),
    WordEntry("AUSTRALIA", "Countries", "Medium", "A country and continent surrounded by the Indian and Pacific oceans."),
    WordEntry("PORTUGAL", "Countries", "Medium", "An Iberian nation on the Atlantic coast famous for maritime explorers."),
    WordEntry("THAILAND", "Countries", "Medium", "A Southeast Asian kingdom renowned for ornate temples and Bangkok."),
    WordEntry("MOROCCO", "Countries", "Medium", "A North African country bordered by the Sahara and the Atlantic."),
    WordEntry("ICELAND", "Countries", "Medium", "A Nordic volcanic island famous for geysers, glaciers, and northern lights."),
    WordEntry("ARGENTINA", "Countries", "Hard", "A South American nation stretching from the Andes to Patagonia."),
    WordEntry("SWITZERLAND", "Countries", "Hard", "An alpine European country famous for neutrality, watches, and precision."),
    WordEntry("SINGAPORE", "Countries", "Hard", "A gleaming island city-state at the southern tip of the Malay Peninsula."),
    WordEntry("INDONESIA", "Countries", "Hard", "The world's largest archipelago nation spanning thousands of tropical islands."),
    WordEntry("MADAGASCAR", "Countries", "Hard", "A large island nation off southeastern Africa known for lemurs and baobabs."),
    # ---------------- SCIENCE ----------------
    WordEntry("GRAVITY", "Science", "Easy", "The natural force that pulls objects with mass toward each other."),
    WordEntry("PHYSICS", "Science", "Easy", "The branch of science studying matter, energy, motion, and force."),
    WordEntry("OXYGEN", "Science", "Easy", "A vital chemical element making up roughly one-fifth of Earth's air."),
    WordEntry("PLANET", "Science", "Easy", "A large celestial body orbiting a star and cleared of debris."),
    WordEntry("ENERGY", "Science", "Easy", "The capacity to do work or produce heat and motion."),
    WordEntry("MOLECULE", "Science", "Medium", "Two or more atoms chemically bonded together as a unit."),
    WordEntry("ELECTRON", "Science", "Medium", "A negatively charged subatomic particle orbiting an atomic nucleus."),
    WordEntry("ECLIPSE", "Science", "Medium", "An astronomical event when one celestial body casts a shadow on another."),
    WordEntry("CATALYST", "Science", "Medium", "A substance that speeds up a chemical reaction without being consumed."),
    WordEntry("NEUTRON", "Science", "Medium", "An uncharged subatomic particle located inside an atom's core."),
    WordEntry("PHOTOSYNTHESIS", "Science", "Hard", "The process by which green plants convert sunlight into chemical fuel."),
    WordEntry("THERMODYNAMICS", "Science", "Hard", "The branch of science governing heat, work, temperature, and entropy."),
    WordEntry("CHROMOSOME", "Science", "Hard", "A thread-like structure inside cells carrying genetic DNA instructions."),
    WordEntry("QUANTUM", "Science", "Hard", "The smallest discrete packet of energy or physical property in subatomic scale."),
    WordEntry("TELESCOPE", "Science", "Hard", "An optical instrument built to observe distant stars and galaxies."),
    # ---------------- MOVIES ----------------
    WordEntry("AVATAR", "Movies", "Easy", "A sci-fi blockbuster set on the lush alien moon Pandora."),
    WordEntry("TITANIC", "Movies", "Easy", "An epic romance set aboard an ill-fated luxury ocean liner."),
    WordEntry("FROZEN", "Movies", "Easy", "An animated Disney musical about two sisters in a snowy kingdom."),
    WordEntry("ROCKY", "Movies", "Easy", "An underdog sports drama about a Philadelphia boxer's title shot."),
    WordEntry("MATRIX", "Movies", "Easy", "A cyberpunk classic where humanity lives inside a simulated reality."),
    WordEntry("INCEPTION", "Movies", "Medium", "A mind-bending thriller about planting an idea inside layered dreams."),
    WordEntry("GLADIATOR", "Movies", "Medium", "A historical epic following a betrayed Roman general forced into arena combat."),
    WordEntry("INTERSTELLAR", "Movies", "Medium", "A space epic about astronauts traveling through a wormhole to save humanity."),
    WordEntry("PARASITE", "Movies", "Medium", "An Oscar-winning Korean dark comedy about two contrasting families."),
    WordEntry("JURASSIC", "Movies", "Medium", "A famous adventure franchise centered on cloned prehistoric dinosaurs."),
    WordEntry("OPPENHEIMER", "Movies", "Hard", "A biographical drama chronicling the scientist behind the atomic project."),
    WordEntry("CASABLANCA", "Movies", "Hard", "A timeless wartime romance set in a Moroccan nightclub."),
    WordEntry("RATATOUILLE", "Movies", "Hard", "An animated tale of a gifted rat dreaming of becoming a Parisian chef."),
    WordEntry("WHIPLASH", "Movies", "Hard", "An intense drama about an ambitious jazz drummer and a ruthless instructor."),
    WordEntry("LABYRINTH", "Movies", "Hard", "A cult fantasy film featuring a teenage girl navigating a goblin maze."),
)


def get_categories() -> list[str]:
    """Return available word categories."""
    return list(CATEGORIES)


def get_words_for(category: str = "Random", difficulty: str | None = None) -> list[WordEntry]:
    """Filter the word bank by category and optional difficulty."""
    pool = list(WORD_BANK)
    if category and category != "Random":
        pool = [entry for entry in pool if entry.category.lower() == category.lower()]
    if difficulty and difficulty in DIFFICULTIES:
        filtered = [entry for entry in pool if entry.difficulty.lower() == difficulty.lower()]
        if filtered:
            pool = filtered
    return pool


def select_word(
    category: str = "Random",
    mode: str = "Easy",
    exclude_words: set[str] | None = None,
    rng: random.Random | None = None,
) -> WordEntry:
    """Select a word matching the chosen category and game mode."""
    generator = rng or random
    if mode == "Challenge":
        # Challenge mode forces random categories and draws from Medium/Hard words.
        pool = [entry for entry in WORD_BANK if entry.difficulty in ("Medium", "Hard")]
    else:
        difficulty = mode if mode in DIFFICULTIES else None
        pool = get_words_for(category=category, difficulty=difficulty)

    if not pool:
        pool = list(WORD_BANK)

    if exclude_words:
        unused = [entry for entry in pool if entry.word not in exclude_words]
        if unused:
            pool = unused

    return generator.choice(pool)


def get_daily_word(target_date: date | None = None) -> WordEntry:
    """Return a deterministic daily challenge word for the given calendar date."""
    day = target_date or date.today()
    digest = hashlib.sha256(day.isoformat().encode("utf-8")).hexdigest()
    index = int(digest, 16) % len(WORD_BANK)
    return WORD_BANK[index]


def validate_custom_word(raw_word: str) -> str:
    """Validate and normalize a custom word for 2-player mode."""
    cleaned = raw_word.strip().upper()
    if len(cleaned) < 3 or len(cleaned) > 16:
        raise ValueError("Custom word must be between 3 and 16 letters long.")
    if not cleaned.isalpha() or not cleaned.isascii():
        raise ValueError("Custom word must contain only English letters (A-Z).")
    return cleaned
