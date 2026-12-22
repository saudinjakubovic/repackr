GENRES = [
    "Action", "Adventure", "RPG", "Horror", "Shooter", "Strategy",
    "Simulation", "Sports", "Racing", "Indie", "Puzzle", "Platformer",
    "Survival", "Open World", "Sandbox", "Fighting", "Stealth",
    "Visual Novel", "Roguelike", "Metroidvania", "Souls-like", "MMO",
]

KEYWORDS = {
    "Horror": ["horror", "survival horror", "scary", "resident evil", "silent hill",
               "outlast", "amnesia", "dead space", "alan wake", "evil within"],
    "Souls-like": ["souls", "elden ring", "dark souls", "sekiro", "bloodborne",
                   "lies of p", "nioh", "soulslike"],
    "RPG": ["rpg", "role-playing", "final fantasy", "baldur", "witcher",
            "skyrim", "fallout", "mass effect", "dragon age", "persona",
            "cyberpunk", "diablo", "pathfinder"],
    "Shooter": ["shooter", "fps", "call of duty", "battlefield", "doom",
                "counter-strike", "halo", "destiny", "far cry", "borderlands",
                "titanfall", "apex"],
    "Action": ["action", "hack and slash", "devil may cry", "god of war",
               "batman arkham", "spider-man", "assassin", "gta", "grand theft"],
    "Adventure": ["adventure", "point and click", "telltale", "life is strange"],
    "Strategy": ["strategy", "rts", "turn-based", "civilization", "total war",
                 "age of empires", "star craft", "xcom", "crusader kings"],
    "Simulation": ["simulator", "simulation", "farming", "euro truck", "the sims",
                   "cities skylines", "planet coaster"],
    "Sports": ["sports", "fifa", "nba 2k", "madden", "pes", "fc 24", "nhl",
               "wwe", "ufc"],
    "Racing": ["racing", "forza", "gran turismo", "need for speed", "f1",
               "dirt", "assetto"],
    "Indie": ["indie", "pixel", "roguelike", "hollow knight", "celeste",
              "hades", "dead cells", "stardew", "undertale", "cuphead",
              "ori and", "binding of isaac"],
    "Roguelike": ["roguelike", "roguelite", "hades", "dead cells", "risk of rain",
                  "binding of isaac", "slay the spire", "enter the gungeon"],
    "Metroidvania": ["metroidvania", "hollow knight", "ori and", "bloodstained",
                     "castlevania", "blasphemous"],
    "Survival": ["survival", "the forest", "rust", "subnautica", "ark ",
                 "dayz", "7 days to die", "green hell", "valheim"],
    "Open World": ["open world", "open-world", "gta", "skyrim", "witcher",
                   "cyberpunk", "red dead", "breath of the wild", "horizon zero"],
    "Sandbox": ["sandbox", "minecraft", "terraria", "garry", "kerbal", "besiege"],
    "Platformer": ["platformer", "mario", "celeste", "hollow knight",
                   "ori and", "little nightmares"],
    "Puzzle": ["puzzle", "portal", "tetris", "the witness", "baba is you",
               "talos principle", "superliminal"],
    "Fighting": ["fighting", "street fighter", "tekken", "mortal kombat",
                 "guilty gear", "smash"],
    "Stealth": ["stealth", "metal gear", "dishonored", "hitman", "splinter cell",
                "thief"],
    "Visual Novel": ["visual novel", "danganronpa", "ace attorney", "steins"],
    "MMO": ["mmo", "mmorpg", "world of warcraft", "final fantasy xiv",
            "guild wars", "elder scrolls online", "lost ark"],
}


def detect_genres(title: str, description: str = "") -> list:
    blob = f"{title} {description}".lower()
    found = set()
    for genre, keys in KEYWORDS.items():
        for k in keys:
            if k in blob:
                found.add(genre)
                break
    if not found:
        found.add("Action")
    return [g for g in GENRES if g in found]
