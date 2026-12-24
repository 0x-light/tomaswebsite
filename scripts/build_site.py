#!/usr/bin/env python3
"""Builds the site's pages from the content below.

Edit the lists (projects, books) or a page's copy here, then run:

    python3 scripts/build_site.py

It writes index.html, work.html, library.html, travels.html, contact.html, the Dia pages,
medici.html, and 404.html at the repo root. Styles live in styles/site.css,
behaviour in scripts/site.js. Both go in the pages themselves, so run this after
changing them too. The writing/ pages are not generated.
"""

import hashlib
import html
import json
import re
import struct
import subprocess
import sys
import unicodedata
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://palmeirim.com"
EMAIL = "tomas@palmeirim.com"


def e(text):
    """Escaped for a page, with a proper apostrophe."""
    return html.escape(re.sub(r"(?<=\w)'(?=\w)", "’", text))


# ── Content ──

PROJECTS = [
    # name, role, description, link
    ("Skiv", "Product, Design, Dev", "AI-powered video hosting with in-video search.", "https://skiv.com/"),
    ("Dia", "Solo", "A simple notes, tasks, and calendar app for iOS and macOS.", "/dia"),
    ("Medici", "Solo", "A tool for saving full-resolution images from zoomable web viewers.", "/medici"),
    ("Sentry", "Solo", "Get the best of your timeline without opening Twitter.", "https://sentry.is"),
    ("Viewport", "Solo", "A portfolio tracker for Hyperliquid, Lighter, and on-chain assets.", "https://viewport.is"),
    ("Three Sigma", "Research", "Code audits and economic risk consulting for crypto protocols.", "https://threesigma.xyz/"),
    ("RetryOn", "Design", "A platform for generating fashion assets without photoshoots.", "https://retryon.com/"),
    ("Unsu", "Product, Design, Dev", "A web-based crypto wallet anyone can use.", "https://unsu.com"),
    ("Guardião", "Design", "Software that detects fraud patterns and alerts citizens to scams.", "https://stopburla.pt/"),
]

READING_NOW = "The Unconsoled"
# The first books on the page. The rest are in OWNED.
BOOKS = [
    # title, year, author, note
    ("The Unconsoled", 1995, "Kazuo Ishiguro", "A famous pianist arrives in a Central European city to give a concert, with no memory of what he has agreed to."),
    ("Medieval Europe", 2016, "Chris Wickham", "A history of Europe from 500 to 1500, told through how power was held, shared, and lost."),
    ("Swann's Way", 1913, "Marcel Proust", "The first volume of In Search of Lost Time. A childhood in Combray, and Swann's long, jealous love for Odette."),
    ("Chess Story", 1942, "Stefan Zweig", "On a liner to Buenos Aires, the world chess champion sits down against a stranger who hasn't touched a board in twenty years."),
    ("The Remains of the Day", 1989, "Kazuo Ishiguro", "An English butler drives across the country and looks back on decades of service to a lord whose politics he never questioned."),
    ("The Invisible Man", 1897, "H. G. Wells", "A scientist arrives in a Sussex village wrapped in bandages. He has made himself invisible and cannot undo it."),
    ("Butcher's Crossing", 1960, "John Williams", "A young Harvard dropout joins a buffalo hunting expedition into the Colorado wilderness."),
    ("Under the Glacier", 1968, "Halldór Laxness", "A young emissary is sent to investigate a pastor who has stopped performing his duties in a remote Icelandic village."),
    ("There Is No Antimemetics Division", 2020, "qntm", "A division that fights things you can't remember."),
    ("Augustus", 1972, "John Williams", "The life of Rome's first emperor told through letters, memoirs, and documents."),
    ("Vol de Nuit", 1931, "Antoine de Saint-Exupéry", "Night mail flights over the Andes."),
    ("Over the Edge of the World", 2003, "Laurence Bergreen", "Magellan's attempt to circumnavigate the globe. Mutiny, starvation, uncharted seas. Only eighteen of the original 260 men made it back."),
    ("Empire of Blue Water", 2007, "Stephan Talty", "Captain Henry Morgan and his pirate army's reign over the Caribbean."),
    ("Heart of Darkness", 1899, "Joseph Conrad", "A steamboat captain travels up the Congo River to retrieve a man named Kurtz."),
    ("Death in Midsummer", 1966, "Yukio Mishima", "Ten stories of aesthetics, violence, and the rituals of beauty and death."),
    ("The Heart of the Matter", 1948, "Graham Greene", "A police officer in colonial West Africa caught between duty, faith, and an impossible situation."),
    ("The Trial", 1925, "Franz Kafka", "A man is arrested one morning. The charge is never revealed."),
    ("Lord of the Flies", 1954, "William Golding", "Schoolboys stranded on a deserted island attempt to govern themselves."),
    ("The Old Man and the Sea", 1952, "Ernest Hemingway", "An aging Cuban fisherman hooks a giant marlin far out in the Gulf Stream."),
    ("The Pearl", 1947, "John Steinbeck", "A poor diver discovers an enormous pearl and dreams of a better life."),
    ("The Lost World", 1912, "Arthur Conan Doyle", "An expedition to a South American plateau discovers a land where prehistoric creatures still roam."),
    ("Brave New World", 1932, "Aldous Huxley", "A future where humans are engineered for contentment, conditioned from birth to accept their place."),
    ("Blindness", 1995, "José Saramago", "A city is struck by an epidemic of white blindness. As the afflicted are quarantined, society unravels. One woman, inexplicably, can still see."),
    ("Tales of the Unexpected", 1979, "Roald Dahl", "Short stories with twist endings. Dahl's adult fiction."),
    ("The New York Trilogy", 1987, "Paul Auster", "Three interlocking detective stories where the investigations turn inward."),
    ("Mahlangeni", 1994, "Kobie Kruger", "A game ranger's wife recounts two decades living in Kruger National Park. Lions at the door, orphaned animals raised by hand."),
    ("The Complete Adventures of Charlie and Mr Willy Wonka", 1978, "Roald Dahl", "Charlie Bucket wins a tour of Willy Wonka's chocolate factory, then leaves it in a glass elevator bound for space."),
    ("The Book of Illusions", 2002, "Paul Auster", "A grieving professor writes about a silent film comedian who vanished in 1929. Then a letter says the man is alive."),
    ("On the Road", 1957, "Jack Kerouac", "Sal Paradise and Dean Moriarty cross America again and again, looking for something neither can name."),
    ("Timbuktu", 1999, "Paul Auster", "A dog named Mr Bones looks for a new home as his owner, a homeless poet, is dying."),
    ("The Shadow of the Wind", 2001, "Carlos Ruiz Zafón", "In postwar Barcelona, a boy finds a forgotten novel and learns that someone is burning every book its author wrote."),
    ("The Collected Stories", 1995, "Ernest Hemingway", "Hemingway's short fiction. War, bullfights, fishing, and Nick Adams growing up in Michigan."),
    ("Cowboy's Secret Life", 1963, "Joan Walsh Anglund", "A small boy in a cowboy hat turns an ordinary day into an adventure. When he chases the cat, it's a lion."),
    ("The Hobbit", 1937, "J. R. R. Tolkien", "Bilbo Baggins leaves his comfortable home to help thirteen dwarves take back their treasure from a dragon."),
    ("Our Man in Havana", 1958, "Graham Greene", "A vacuum cleaner salesman in Cuba is recruited as a British spy and invents his reports. Then they start to come true."),
    ("Fictions", 1944, "Jorge Luis Borges", "Short stories about an infinite library, forking time, and books that don't exist."),
    ("Train Dreams", 2002, "Denis Johnson", "The life of a railway worker in the forests of Idaho, as the old West quietly turns into the new one around him."),
    ("Peter Pan", 1911, "J. M. Barrie", "A boy who won't grow up takes Wendy and her brothers to Neverland, home of the lost boys and Captain Hook."),
    ("Meditations", 180, "Marcus Aurelius", "Notes a Roman emperor wrote to himself on duty, death, and keeping calm."),
    ("The Penguin Book of English Short Stories", 1967, "Christopher Dolley", "Sixteen English short stories, among them The Signalman by Charles Dickens."),
    ("What Am I Doing Here", 1989, "Bruce Chatwin", "Essays, profiles, and travel stories that Chatwin chose shortly before he died."),
    ("My Family and Other Animals", 1956, "Gerald Durrell", "The Durrells leave England for Corfu in the 1930s, where the youngest fills the house with animals."),
    ("The Old Man Who Read Love Stories", 1989, "Luis Sepúlveda", "An old man in the Ecuadorian Amazon only wants to read his romance novels, but has to hunt a wild cat that is killing people."),
    ("The 2 Oz. Backpacker", 1982, "Robert S. Wood", "A pocket manual for hikers. Building fires, treating water, finding the way, and getting found."),
    ("The Melancholy Death of Oyster Boy", 1997, "Tim Burton", "Short poems about odd, unlucky children, with Burton's own drawings."),
    ("The Adventure of the Christmas Pudding", 1960, "Agatha Christie", "Six mysteries, five for Hercule Poirot and one for Miss Marple."),
    ("The Hollow", 1946, "Agatha Christie", "Poirot arrives for lunch at a country house and finds a doctor dying by the swimming pool, his wife standing over him with a revolver."),
    ("The Fellowship of the Ring", 1954, "J. R. R. Tolkien", "Frodo inherits a ring that must be destroyed, and sets out with eight companions to do it."),
    ("Le Petit Nicolas", 1960, "René Goscinny", "A French schoolboy tells of the trouble he and his friends get into. Drawings by Sempé."),
    ("The Viking Gods", 1220, "Snorri Sturluson", "Tales of Odin, Thor, and Loki, from the Edda that Snorri wrote in Iceland around 1220."),
    ("A Confissão da Leoa", 2012, "Mia Couto", "Lions are killing the women of a village in Mozambique. A hunter and a young woman who lives there take turns telling the story."),
    ("Dragonology", 2003, "Dugald Steer", "A field guide to dragons, presented as the work of a Victorian expert."),
    ("The Dragonology Handbook", 2005, "Dugald Steer", "A practical course in dragons, to go with Dragonology."),
    ("Cãopêndio", 2015, "Tóssan", "A humorous guide to rare breeds of dog, drawn by Tóssan."),
    ("Treasure Island", 1883, "Robert Louis Stevenson", "A boy finds a pirate's map and sails for buried gold, with Long John Silver as the ship's cook."),
    ("Harassment Architecture", 2019, "Mike Ma", "A young man's violent, almost plotless tirade against modern life."),
    ("The Hound of Death", 1933, "Agatha Christie", "Twelve stories, mostly of the supernatural, and among them The Witness for the Prosecution."),
    ("Harry Potter and the Philosopher's Stone", 1997, "J. K. Rowling", "An orphan learns on his eleventh birthday that he is a wizard, and leaves for Hogwarts."),
    ("Harry Potter and the Chamber of Secrets", 1998, "J. K. Rowling", "Students are being turned to stone, and only Harry can hear the voice in the walls."),
    ("Harry Potter and the Prisoner of Azkaban", 1999, "J. K. Rowling", "A prisoner escapes from Azkaban, and everyone believes he is coming for Harry."),
    ("Harry Potter and the Goblet of Fire", 2000, "J. K. Rowling", "Harry is entered against his will in a dangerous tournament between three schools of magic."),
    ("Harry Potter and the Order of the Phoenix", 2003, "J. K. Rowling", "The Ministry denies that Voldemort is back, so Harry teaches his classmates to fight in secret."),
    ("Harry Potter and the Half-Blood Prince", 2005, "J. K. Rowling", "Harry finds an old potions book full of a stranger's notes, and learns from Dumbledore how Voldemort came to be."),
    ("Harry Potter and the Deathly Hallows", 2007, "J. K. Rowling", "Harry, Ron, and Hermione leave school to find and destroy what keeps Voldemort alive."),
    ("Northern Lights", 1995, "Philip Pullman", "In a world where everyone's soul is an animal at their side, Lyra travels north to find stolen children."),
    ("The Subtle Knife", 1997, "Philip Pullman", "Will steps through a window into another world, where he meets Lyra and a knife that can cut between worlds."),
    ("The Amber Spyglass", 2000, "Philip Pullman", "Lyra and Will travel to the land of the dead as a war against heaven begins."),
    ("Lolita", 1955, "Vladimir Nabokov", "Humbert Humbert defends, in beautiful and unreliable prose, his abuse of a twelve-year-old girl."),
    ("The Mysterious Island", 1875, "Jules Verne", "Five men escape the American Civil War in a balloon and crash on an uncharted island. As they build a life there, someone unseen helps them."),
    ("The Honorary Consul", 1973, "Graham Greene", "In northern Argentina, revolutionaries set out to kidnap the American ambassador and take an unimportant British consul by mistake."),
]

# The rest of the library, in the order it stands on the shelves. The year is
# when the book first came out: below zero is BC, None is unknown.
OWNED = [
    # title, year, author, note
    ("Mr Five Per Cent", 2019, "Jonathan Conlin", "The life of Calouste Gulbenkian, an Armenian from Istanbul who owned a twentieth of Iraq's oil and spent his last years in a Lisbon hotel."),
    ("Necronomicon: The Best Weird Tales", 2008, "H. P. Lovecraft", "Lovecraft's best-known stories, in which curious men look too closely and find a universe that has never noticed them."),
    ("The Diversity of Life", 1992, "Edward O. Wilson", "How evolution filled the earth with species, and how quickly one of them is emptying it."),
    ("Selected Short Stories", 1962, "William Faulkner", "Stories, most of them from a Mississippi where the past still sits down to dinner with everyone."),
    ("A View from the Bridge / All My Sons", 1955, "Arthur Miller", "Two plays about men who would do anything for their families, and what that turns out to mean."),
    ("The Time Machine", 1895, "H. G. Wells", "A Victorian inventor travels eight hundred thousand years ahead to see what has become of us."),
    ("Unqualified Reservations, Volume 1", 2023, "Curtis Yarvin", "Early essays from the blog where Yarvin, writing as Mencius Moldbug, made his case against democracy."),
    ("Solaris", 1961, "Stanisław Lem", "Scientists orbit a planet covered by a living ocean. They study it, and it begins to study them."),
    ("Death of a Salesman", 1949, "Arthur Miller", "Over a single day, an ageing travelling salesman argues with his sons, his memories, and the life he was promised."),
    ("The Grapes of Wrath", 1939, "John Steinbeck", "The Joads lose their Oklahoma farm to dust and debt, and drive west to a California that doesn't want them."),
    ("A Sport and a Pastime", 1967, "James Salter", "A Yale dropout and a French shopgirl drive through provincial France in a borrowed car. The man telling us admits he made some of it up."),
    ("The Three-Body Problem", 2008, "Cixin Liu", "During the Cultural Revolution, a secret base sends a signal into space. Decades later, scientists begin to die."),
    ("The Dark Forest", 2008, "Cixin Liu", "Humanity has four centuries to prepare and no way to keep a secret. Four people are asked to plan its defence inside their own heads."),
    ("Death's End", 2010, "Cixin Liu", "An engineer wakes from hibernation into an uneasy peace, and is asked to decide more than anyone should."),
    ("Atomic Habits", 2018, "James Clear", "The case for changing your life one per cent at a time, and for arranging the room so that it happens by itself."),
    ("Smarter Faster Better", 2016, "Charles Duhigg", "Eight ideas about getting things done, told through pilots, poker players, marines, and the makers of Frozen."),
    ("Nuclear War", 2024, "Annie Jacobsen", "A missile is launched at Washington. The next seventy-two minutes, one at a time."),
    ("In Patagonia", 1977, "Bruce Chatwin", "A scrap of prehistoric skin in his grandmother's cabinet sends Chatwin to the end of the Americas, among outlaws, exiles, and Welsh farmers."),
    ("A Tale of Two Cities", 1859, "Charles Dickens", "London and Paris in the years of the guillotine, and two men who look alike and love the same woman."),
    ("The Sagas of Icelanders", 2000, "Various", "Farmers, outlaws, and poets in the first centuries of Iceland, their feuds told without a raised voice."),
    ("Moby-Dick", 1851, "Herman Melville", "Ishmael signs on to a whaler and learns, too far from land, that the captain is hunting a single whale."),
    ("Remembrance of Things Past, Volume 3", 1927, "Marcel Proust", "The last stretch of Proust's novel, from The Captive to Time Regained, in one volume."),
    ("For Whom the Bell Tolls", 1940, "Ernest Hemingway", "In the Spanish Civil War, an American has three days behind enemy lines to blow up a bridge, and finds a whole life in them."),
    ("The Divine Comedy", 1321, "Dante Alighieri", "Lost in a dark wood halfway through his life, Dante is led down through Hell, up Purgatory, and into Paradise."),
    ("Atlas Shrugged", 1957, "Ayn Rand", "One by one, the people who keep America running disappear, and a railway heiress wants to know why."),
    ("The Magic Mountain", 1924, "Thomas Mann", "Hans Castorp goes up to a sanatorium in Davos to see his cousin for three weeks. Up there, time works differently."),
    ("The Feast of the Goat", 2000, "Mario Vargas Llosa", "The last day of the dictator Trujillo, seen by the man himself, by those waiting to kill him, and by a woman who comes home decades later."),
    ("Oracle Night", 2003, "Paul Auster", "A writer recovering from an illness buys a blue notebook in Brooklyn, and what he writes in it begins to lean on his life."),
    ("Antifragile", 2012, "Nassim Nicholas Taleb", "Some things break under stress and some survive it. Taleb is interested in a third kind, which improves."),
    ("The Club of Queer Trades", 1905, "G. K. Chesterton", "A London club admits only those who have invented an entirely new way of earning a living. Six stories, each with a member to discover."),
    ("The Snow Leopard", 1978, "Peter Matthiessen", "After his wife's death, Matthiessen walks into the Himalaya with a biologist, hoping to see an animal that almost no one has."),
    ("Patagonia Express", 1995, "Luis Sepúlveda", "Sepúlveda leaves a Chilean prison for exile, and years later takes the long road back to the south."),
    ("Siddhartha", 1922, "Hermann Hesse", "In the time of the Buddha, a Brahmin's son leaves home to find peace, and tries hunger, love, and money in turn."),
    ("Field Guide to Mammals of North America", 2006, "Fiona A. Reid", "The wild mammals of a continent, painted and mapped, with the small marks that tell one mouse from another."),
    ("Dubliners", 1914, "James Joyce", "Fifteen stories of a city that people dream of leaving and seldom do."),
    ("The Man Who Was Thursday", 1908, "G. K. Chesterton", "A poet working for Scotland Yard joins a council of seven anarchists, each named after a day of the week."),
    ("Ways of Escape", 1980, "Graham Greene", "Greene looks back on the novels he wrote, and on the wars and far countries he went to, mostly to avoid boredom."),
    ("The Comedians", 1966, "Graham Greene", "Three men named Brown, Smith, and Jones arrive by ship in Papa Doc's Haiti, where playing a part is how you stay alive."),
    ("Meditations on First Philosophy", 1641, "René Descartes", "Descartes doubts everything he can, even his own hands, to see whether anything is left standing."),
    ("Short Stories", 1946, "Nathaniel Hawthorne", "Puritan New England after dark. Ministers, scientists, and good neighbours, each with something to hide."),
    ("A Quiet Place", 1975, "Seichō Matsumoto", "A civil servant's wife dies of a heart attack in a part of Tokyo she had no reason to visit. Politely, he begins to ask why."),
    ("Ideologias Políticas", 1964, "Adriano Moreira", "The political doctrines of the modern world, set out by a Lisbon professor who had just left government."),
    ("Aesop's Fables", -600, "Aesop", "Foxes, lions, crows, and ants behave exactly like us, briefly, and then comes the moral."),
    ("Design as Art", 1966, "Bruno Munari", "Short essays on lamps, road signs, chairs, and faces, by an artist who wanted art to be of use."),
    ("The Great Gatsby", 1925, "F. Scott Fitzgerald", "One summer on Long Island, Nick Carraway rents a house beside a man who gives enormous parties and seems to be waiting for someone."),
    ("In Cold Blood", 1966, "Truman Capote", "In 1959 a farming family in Kansas is murdered for almost nothing. Capote follows the town, the detectives, and the two killers."),
    ("Palmeirim de Inglaterra", 1567, "Francisco de Morais", "The adventures of a knight and his twin brother, in the romance the priest spares when he burns Don Quixote's library."),
    ("Liar's Poker", 1989, "Michael Lewis", "An art history graduate talks his way into Salomon Brothers in the eighties, and watches the bond market lose its mind."),
    ("The Complete Fables", -600, "Aesop", "All the fables that survive, including the ones nobody tells to children. They are ruder and harder than the famous few."),
    ("Complete Short Stories", 2005, "Graham Greene", "All of Greene's short fiction, from the boys who take a house apart in The Destructors to his comedies of love and marriage."),
    ("Resurrection", 1899, "Leo Tolstoy", "A nobleman sits on a jury and recognises the accused. Years ago he wronged her, and no one else in the room knows."),
    ("The Inferno", 1314, "Dante Alighieri", "The first part of the Comedy. Dante goes down through nine circles of Hell, with Virgil as his guide, and keeps meeting people he knew."),
    ("Invisible Cities", 1972, "Italo Calvino", "Marco Polo describes fifty-five impossible cities to Kublai Khan, as evening falls on an empire too large to see."),
    ("Stoner", 1965, "John Williams", "A farmer's son is sent to university to study soil, hears a sonnet in class, and stays for good. An unremarkable life, told with complete attention."),
    ("The Conquest of New Spain", 1632, "Bernal Díaz del Castillo", "A foot soldier of Cortés, old and losing his sight, sets down what he saw on the march to Mexico, because the historians had it wrong."),
    ("Zen and the Art of Motorcycle Maintenance", 1974, "Robert M. Pirsig", "A father and son ride from Minnesota to California. On the way he takes apart the engine, the idea of quality, and his own past."),
    ("Gravity's Rainbow", 1973, "Thomas Pynchon", "London, 1944. The rockets keep falling where an American lieutenant has been with a woman, and everyone wants to know why."),
    ("Extraordinary Popular Delusions and the Madness of Crowds", 1841, "Charles Mackay", "Tulips, alchemists, witch hunts, and the South Sea Bubble. A Scottish journalist's catalogue of what people will believe once everyone else does."),
    ("The Complete Calvin and Hobbes", 2005, "Bill Watterson", "Every strip about a boy and his tiger, who is stuffed for everyone else and very much alive for him."),
    ("Nathan Never 94: La dama di ghiaccio", 1999, "Sergio Bonelli Editore", "Nathan Never, a detective of the future, guards a mission to an asteroid and the enormous diamond on it. Space pirates want it too."),
    ("Surely You're Joking, Mr. Feynman!", 1985, "Richard P. Feynman", "A physicist cracks safes at Los Alamos, joins a samba band in Rio, and wins a Nobel Prize, mostly out of curiosity."),
    ("Rupert of Hentzau", 1898, "Anthony Hope", "The sequel to The Prisoner of Zenda. A queen's letter falls into the wrong hands, and an Englishman is needed in Ruritania again."),
    ("Devil House", 2022, "John Darnielle", "A true-crime writer moves into a California house where two people were killed in the eighties, and starts to doubt his trade."),
    ("Xenosystems", 2024, "Nick Land", "Essays from Nick Land's blog, in which capital is an intelligence that nobody is steering."),
    ("Just Kids", 2010, "Patti Smith", "New York, 1967. Patti Smith and Robert Mapplethorpe have no money, a small room, and a promise to look after each other."),
    ("Preface to Plato", 1963, "Eric A. Havelock", "Why did Plato want the poets out of his city? Havelock's answer is the moment Greece learned to write."),
    ("Mainstream", 2010, "Frédéric Martel", "Martel meets the people who make global hits, from Hollywood to Bollywood, to see how entertainment became a kind of power."),
    ("Journey to the End of the Night", 1932, "Louis-Ferdinand Céline", "Bardamu goes from the trenches to colonial Africa, Detroit, and the poor suburbs of Paris, and is rude about all of it."),
    ("The Book of Palms", 2010, "Carl Friedrich Philipp von Martius", "Martius spent three years in Brazil, came home to Munich, and set out to describe every palm then known. These are the plates."),
    ("Bosch: The Complete Works", 2013, "Stefan Fischer", "Every painting and drawing by the man who filled Hell with birds, knives, and musical instruments."),
    ("Enciclopédia Luso-Brasileira de Cultura, Volume 14", None, "Editorial Verbo", "One stray volume of a Portuguese encyclopaedia. Everything there is to know, for a few letters of the alphabet."),
    ("The Republic", -375, "Plato", "Socrates is asked what justice is, and designs a whole city to find it."),
    ("Titan", 1998, "Ron Chernow", "The life of John D. Rockefeller, a quiet bookkeeper and churchgoer who came to refine nine-tenths of America's oil."),
    ("Within a Budding Grove", 1919, "Marcel Proust", "The narrator's first love in Paris, then a summer by the sea at Balbec, where a band of girls comes walking along the front."),
    ("The Guermantes Way", 1920, "Marcel Proust", "The narrator falls under the spell of a duchess, and is at last let into the drawing rooms he has dreamed of."),
    ("Sodom and Gomorrah", 1921, "Marcel Proust", "Hidden in a courtyard, the narrator learns something about the Baron de Charlus that changes how he sees everyone."),
    ("The Captive & The Fugitive", 1923, "Marcel Proust", "The narrator keeps Albertine in his Paris apartment and wants to know where she has been every hour. Jealousy, in two parts."),
    ("Time Regained", 1927, "Marcel Proust", "After years away, the narrator returns to Paris and goes to a party, where everyone he knew has grown old."),
    ("East of Eden", 1952, "John Steinbeck", "Two families in the Salinas Valley live out the story of Cain and Abel, one generation after another, hoping for a different ending."),
    ("Emperor of Rome", 2023, "Mary Beard", "What Roman emperors did all day. Dinners, paperwork, travel, and the question of who might be trying to kill them."),
    ("The Diamond as Big as the Ritz", 1922, "F. Scott Fitzgerald", "A student goes home for the summer with a classmate whose father is richer than anyone is supposed to know."),
    ("A Big Boy Did It and Ran Away", 2001, "Christopher Brookmyre", "A schoolteacher and new father catches sight of an old friend, who has been dead for years."),
    ("The Lean Startup", 2011, "Eric Ries", "Build the smallest thing that could teach you something, show it to people, and believe what they do."),
    ("The Earthsea Quartet", 1993, "Ursula K. Le Guin", "Four novels of a world of islands, where magic lies in knowing the true names of things. A proud boy learns them too quickly."),
    ("As Vidas Paralelas de Sherlock Holmes, Segunda Parte", None, "Joel Lima", "The second of two Portuguese volumes on the other lives of Sherlock Holmes."),
    ("A Caribbean Mystery", 1964, "Agatha Christie", "Miss Marple is on holiday in the West Indies when a major offers to show her a photograph of a murderer, then thinks better of it."),
    ("Tales from Hans Andersen", 1978, "Hans Christian Andersen", "Mermaids, tin soldiers, and an emperor with nothing on. Andersen is sadder than you remember."),
    ("The Art of Tim Burton", 2009, "Leah Gallo", "Forty years of sketches, doodles, and paintings from Burton's own archive, with monsters and unhappy children among them."),
    ("Calouste Gulbenkian: Coleccionador", 1969, "José de Azeredo Perdigão", "How Gulbenkian built his collection, piece by patient piece, told by the lawyer who then saw a museum built for it."),
    ("The 2001 File", 2015, "Christopher Frayling", "The drawings of Harry Lange, who left NASA to design the spacecraft of 2001 for Stanley Kubrick."),
    ("Hiero's Journey", 1973, "Sterling E. Lanier", "Thousands of years after a nuclear war, a priest rides a giant moose through what was once Canada, in search of a forgotten thing called a computer."),
    ("Faust I", 1808, "Johann Wolfgang von Goethe", "A scholar who has studied everything and is sure of nothing makes a wager with the devil. Then he meets Margarete."),
    ("Faust II", 1832, "Johann Wolfgang von Goethe", "Faust and Mephistopheles go out into the great world, to an emperor's court, ancient Greece, and Helen of Troy."),
    ("Death of a Harvard Freshman", 1984, "Victoria Silver", "A Harvard freshman is murdered, and a classmate begins to suspect the others in their seminar on the Russian Revolution."),
    ("O Mandarim", 1880, "Eça de Queirós", "Ring a bell, and far away in China a mandarin dies and leaves you his fortune. A clerk in Lisbon rings it."),
    ("Survival Tips", 2002, "Clive Johnson", "How to find water, build a shelter, and get home, whether from a mountain, a desert, or the open sea."),
    ("Os Lusíadas", 1572, "Luís de Camões", "Vasco da Gama sails for India while the gods argue over whether he should arrive. By a poet who made the voyage himself."),
    ("World Order", 2014, "Henry Kissinger", "Every civilisation has taken its own idea of order for the only one. Kissinger asks what happens when they have to share a world."),
    ("Twenty Chickens for a Saddle", 2008, "Robyn Scott", "A childhood in Botswana, with a flying doctor for a father, lessons at home, and a house that used to be a cowshed."),
    ("1587, A Year of No Significance", 1981, "Ray Huang", "A year in which nothing much happened in Ming China, and in which you can watch an empire beginning to fail."),
    ("The Unbearable Lightness of Being", 1984, "Milan Kundera", "Prague, 1968. A surgeon, his wife, his mistress, and her lover, each deciding how much a life should weigh."),
    ("East of West, Volume 1", 2013, "Jonathan Hickman", "In an America broken into seven nations, three of the Four Horsemen wake as children and go looking for the fourth."),
    ("Macbeth", 1606, "William Shakespeare", "Three witches tell a soldier he will be king. He decides not to wait."),
    ("King Lear", 1606, "William Shakespeare", "An old king divides his kingdom among his daughters by how well they flatter him. The one who loves him says nothing."),
    ("Metamorphoses", 8, "Ovid", "Some two hundred and fifty myths, from the making of the world to Julius Caesar, in which everyone is turned into something else."),
    ("The Complete Writings", -300, "Zhuangzi", "Parables of butchers, butterflies, and useless trees, from a thinker who turned down high office to stay in the mud."),
    ("Lord Jim", 1900, "Joseph Conrad", "A young ship's officer fails himself in a single moment, and goes further and further east to live it down."),
    ("Typhoon and Other Stories", 1903, "Joseph Conrad", "A captain with no imagination steers his steamer straight into the worst storm of his life."),
    ("Absalom, Absalom!", 1936, "William Faulkner", "Thomas Sutpen rides into Mississippi in 1833 with a plan to found a dynasty. Decades later, people are still trying to work out what happened."),
    ("The Sacred and the Profane", 1957, "Mircea Eliade", "For most of history, some places and days were holy and the rest were not. Eliade on what that was like, and what is left of it."),
    ("Beware of Pity", 1939, "Stefan Zweig", "A young officer asks a girl to dance, not having noticed that she cannot walk. His apology is where the trouble begins."),
    ("The Selected Works of T. S. Spivet", 2009, "Reif Larsen", "A twelve-year-old who maps everything leaves his Montana ranch by freight train, to collect a prize from a museum that thinks he is an adult."),
    ("Cross-Sections: Castle", 1994, "Stephen Biesty", "A castle under siege, cut into slices, with everyone inside still going about their business."),
    ("The Way Things Work", 1988, "David Macaulay", "Levers, locks, engines, and computers, explained with drawings and a number of patient mammoths."),
    ("More Incredible Cross-Sections", 1996, "Stephen Biesty", "More buildings and machines sliced open, each full of tiny people who haven't noticed."),
    ("Cross-Sections: Man-of-War", 1993, "Stephen Biesty", "A warship of Nelson's time, opened deck by deck, from the captain's cabin to the bottom of the hold."),
    ("Incredible Cross-Sections of Everything", 1997, "Stephen Biesty", "How things are made, from milk and doughnuts to a Saturn V rocket, taken apart step by step and drawn by hand."),
    ("Incredible Cross-Sections", 1992, "Stephen Biesty", "A castle, a coal mine, an ocean liner, a steam train. Eighteen things cut open so you can see what everyone inside is doing."),
    ("Exploring Space", 2017, "Martin Jenkins", "From Galileo's telescope to the rovers on Mars, with the spacecraft cut open to show how people live in them."),
    ("Memorial de Aires", 1908, "Machado de Assis", "A retired diplomat in Rio writes down, with great tact, the joys and losses of an elderly couple he visits. Machado's last novel."),
    ("2666", 2004, "Roberto Bolaño", "Four scholars look for a vanished German novelist, and the trail leads to a city in the Mexican desert where women are being murdered."),
    ("Mammoth Science", 2020, "David Macaulay", "The big ideas of science, from atoms to gravity, put to the test by a herd of mammoths."),
    ("Castle", 1977, "David Macaulay", "How a castle in thirteenth-century Wales goes up, stone by stone and in pen and ink, along with the town around it."),
    ("Dinotopia", 1992, "James Gurney", "A scientist and his son are shipwrecked in 1862 on an island where people and dinosaurs live side by side."),
    ("Mammoth Math", 2022, "David Macaulay", "Numbers, shapes, and probability, demonstrated by mammoths who take the work seriously."),
    ("Cathedral", 1973, "David Macaulay", "An imagined French town builds a Gothic cathedral. It takes eighty-six years, and few who start it will see it done."),
    ("Don Quixote", 1605, "Miguel de Cervantes", "A country gentleman reads too many romances and rides out to be a knight. His neighbour comes along for the promise of an island."),
    ("Lello Universal", None, "José Lello and Edgar Lello", "An encyclopaedic dictionary of Portuguese, from the bookshop in Porto with the red staircase."),
    ("Blood Meridian", 1985, "Cormac McCarthy", "A boy of fourteen runs away from Tennessee and falls in with a gang of scalp hunters on the Mexican border. The judge rides with them."),
    ("The Brothers Karamazov", 1880, "Fyodor Dostoevsky", "Three brothers, a father they have reason to hate, and a crime that makes each of them answer for what he believes."),
    ("When China Rules the World", 2009, "Martin Jacques", "Jacques argues that China won't become Western as it grows rich, and that the rest of us will have to adjust."),
    ("Independent People", 1934, "Halldór Laxness", "After eighteen years in service, Bjartur buys a patch of Icelandic moor. He will owe nothing to anyone, whatever it costs his family."),
    ("Touchpoints: Birth to Three", 1992, "T. Berry Brazelton", "A paediatrician on the first three years, when a child often slips back just before a great leap forward."),
    ("The World of Peter Rabbit", 1902, "Beatrix Potter", "A rabbit in a blue jacket, a hedgehog who takes in washing, and a gardener with a rake, painted as carefully as real neighbours."),
    ("The Structure of Scientific Revolutions", 1962, "Thomas S. Kuhn", "Science doesn't only pile up facts. Every so often, Kuhn says, it changes its mind about what the facts are."),
    ("Arsène Lupin versus Herlock Sholmès", 1908, "Maurice Leblanc", "France's best thief against England's best detective, whose name was changed after Conan Doyle complained."),
    ("Confessions of Felix Krull", 1954, "Thomas Mann", "A charming young man finds that people would rather be deceived, and makes it his profession. Mann's last novel, left unfinished."),
    ("Nineteen Eighty-Four", 1949, "George Orwell", "Winston Smith rewrites old newspapers for the Party, and one day buys a diary."),
    ("Our Little Adventures", 2020, "Tabitha Paige", "Three board books in which a fox, a hedgehog, and a rabbit each go out to do something kind for a friend."),
    ("How It Works: The Baby", 2017, "Jason Hazeley and Joel Morris", "A spoof of the old Ladybird books, for new parents too tired to read anything longer."),
    ("Winnie-the-Pooh: The Complete Collection", 1926, "A. A. Milne", "A bear of very little brain and his friends in the Hundred Acre Wood, where nothing is ever urgent for long."),
    ("Ricky, Rocky and Ringo Go to the Moon", 1986, "Mauri Kunnas", "Three friends fly to the moon, in a picture book by Finland's best-loved illustrator of animals in trousers."),
    ("Confessions", 400, "Saint Augustine", "Augustine looks back on some stolen pears, a restless youth, and a mother who would not give up on him, and tells it all to God."),
    ("The War of the Peloponnesians and the Athenians", -400, "Thucydides", "A general exiled by Athens writes the history of the war that ruined it. He meant it to last for ever, and so far it has."),
    ("Breakneck", 2025, "Dan Wang", "China is run by engineers, and builds. America is run by lawyers, and objects. Dan Wang has lived in both."),
    ("Beautiful Book Designs", 2016, "Hiroshi Unno", "Bindings, type, and title pages from the Middle Ages to the twentieth century, for people who do judge a book by its cover."),
    ("2001: A Space Odyssey", 1968, "Arthur C. Clarke", "Something was left among the apes, and something was buried on the moon. A ship is sent to find out why."),
    ("The Leopard", 1958, "Giuseppe Tomasi di Lampedusa", "Sicily, 1860. Garibaldi lands, and a prince watches his nephew join the winning side so that everything can stay as it is."),
    ("If on a Winter's Night a Traveller", 1979, "Italo Calvino", "You sit down with the new novel by Italo Calvino, and it breaks off. So does the next one. You go looking for the rest."),
    ("Beautiful Star", 1962, "Yukio Mishima", "Each member of a family outside Tokyo comes to believe they are from another planet, and together they set out to save this one from the bomb."),
    ("So Long, See You Tomorrow", 1980, "William Maxwell", "An old man remembers a murder in farming country in the twenties, and the friend he once passed in a school corridor without a word."),
    ("Pale Fire", 1962, "Vladimir Nabokov", "A poem of 999 lines, and the commentary of a neighbour who is sure it's really about him."),
    ("Tokyo Express", 1958, "Seichō Matsumoto", "A couple is found dead on a beach, plainly a lovers’ suicide. Two detectives and a railway timetable disagree."),
    ("One Hundred Years of Solitude", 1967, "Gabriel García Márquez", "Seven generations of the Buendía family in Macondo, a town where the dead drop by and the same names keep coming back."),
    ("Game Theory: A Very Short Introduction", 2007, "Ken Binmore", "How to decide when the outcome depends on what everyone else decides, from poker to evolution."),
    ("A Fortunate Man", 1904, "Henrik Pontoppidan", "A clergyman's son leaves Jutland for Copenhagen with plans for a great canal, and is lucky in everything except himself."),
    ("Risk: A Very Short Introduction", 2011, "Baruch Fischhoff and John Kadvany", "How we judge danger, how experts measure it, and why the two seldom agree."),
    ("From Third World to First", 2000, "Lee Kuan Yew", "Singapore's first prime minister explains how an island with hardly any water of its own became one of the richest places on earth."),
]

# Countries only: England and Scotland are one country, the Azores are Portugal.
# To add one, use its two-letter code. The optional note is shown when the row
# opens; without one, the globe does the talking.
PLACES = [
    # code, note
    ("PT", ""),
    ("ES", ""),
    ("FR", ""),
    ("BE", ""),
    ("DE", ""),
    ("IT", ""),
    ("VA", ""),
    ("GB", ""),
    ("IE", ""),
    ("IS", ""),
    ("FI", ""),
    ("GE", ""),
    ("AM", ""),
    ("AE", ""),
    ("IN", ""),
    ("TH", ""),
    ("MY", ""),
    ("ID", ""),
    ("MA", ""),
    ("EH", ""),
    ("MR", ""),
    ("ML", ""),
    ("SN", ""),
    ("GM", ""),
    ("GW", ""),
    ("ST", ""),
    ("ZM", ""),
    ("MW", ""),
    ("MZ", ""),
    ("ZW", ""),
    ("BW", ""),
    ("NA", ""),
    ("ZA", ""),
    ("LS", ""),
    ("CA", ""),
    ("US", ""),
    ("CU", ""),
    ("CR", ""),
    ("VE", ""),
    ("BR", ""),
    ("BO", ""),
    ("PY", ""),
    ("UY", ""),
    ("AR", ""),
    ("CL", ""),
    ("AU", ""),
    ("NZ", ""),
    ("FJ", ""),
]

DIA_FEATURES = [
    ("Notes", "Autosave, links, pinning, archives, sharing, and export."),
    ("Tasks", "Quick scheduling, repeating reminders, reordering, and actionable notifications."),
    ("Agenda", "Calendar events and scheduled tasks in one chronological view."),
    ("Calendars", "Apple Calendar, Apple Reminders, and Google Calendar integration."),
    ("Your files", "Store them locally or sync through your own iCloud Drive folder."),
    ("No account", "No advertising, tracking, analytics, or developer-operated cloud."),
]

DIA_PRIVACY = [
    "Dia does not collect your personal data. It has no developer-operated servers, accounts, advertising, analytics, tracking, or telemetry.",
    "Your notes, tasks, preferences, and reminder information stay on your device or in a folder you choose. If you use iCloud Drive, Calendar, Reminders, Maps, or another system service, that service may process or synchronize data under its own privacy policy. Dia’s developer cannot access it.",
    'If you connect Google Calendar to invite guests, Dia sends the event details and guest email addresses directly to Google. This information is used only to create the event and send invitations. Dia does not read your existing Google Calendar events, and its developer does not receive your Google data. Dia’s use of Google data complies with the <a href="https://developers.google.com/terms/api-services-user-data-policy">Google API Services User Data Policy</a>, including its Limited Use requirements.',
    "You control your data through Dia, your selected storage folder, device settings, and connected services. Uninstalling Dia removes app-local data, but may not remove files or events stored separately in iCloud, Calendar, Reminders, or Google Calendar.",
    f'Questions: <a href="mailto:{EMAIL}">{EMAIL}</a>',
]

DIA_TERMS = [
    "You may use Dia for lawful, personal purposes. Dia is licensed, not sold. You may not redistribute, sell, disrupt, or misuse the app.",
    "You own the notes, tasks, and other content you create or import. You are responsible for maintaining appropriate backups.",
    "Dia may interact with services provided by Apple, Google, and other applications you choose. Those services are governed by their own terms and privacy policies.",
    "Dia is provided “as is,” without guarantees of uninterrupted or error-free operation. Reminders, notifications, synchronization, and storage can fail, so do not rely on Dia for emergencies or critical deadlines.",
    "To the extent permitted by law, the Dia team is not liable for data loss or indirect damages arising from your use of Dia. Nothing in these Terms limits consumer rights that cannot legally be limited.",
    f'We may update Dia or these Terms when necessary. Questions: <a href="mailto:{EMAIL}">{EMAIL}</a>',
]

DIA_SUPPORT = [
    f'Email <a href="mailto:{EMAIL}">{EMAIL}</a>. Include the device and operating system version you use, along with a short description of the issue.',
]

# Markup the Medici tool (scripts/medici.js) looks up by id. Keep the ids as they are.
MEDICI_TOOL = """
      <div class="medici-tool" data-medici>
        <form class="medici-form" id="medici-form">
          <label class="medici-label" for="medici-source">URL</label>
          <textarea id="medici-source" class="medici-source" rows="3" spellcheck="false" autocomplete="off" placeholder="Paste URL here"></textarea>

          <div class="medici-actions">
            <button id="medici-analyze" class="medici-button" type="submit">Get Image</button>
            <label class="medici-format">
              <span class="medici-label">Format</span>
              <select id="medici-output">
                <option value="image/jpeg">JPEG</option>
                <option value="image/png">PNG, lossless</option>
              </select>
            </label>
          </div>
        </form>

        <section id="medici-status" class="medici-section" aria-live="polite" hidden>
          <div class="medici-alert" id="medici-alert" hidden></div>
          <dl id="medici-stats" class="medici-stats" hidden>
            <div>
              <dt>Detected</dt>
              <dd id="medici-detected">-</dd>
            </div>
            <div>
              <dt>Size</dt>
              <dd id="medici-size">-</dd>
            </div>
            <div>
              <dt>Tiles</dt>
              <dd id="medici-tiles">-</dd>
            </div>
            <div>
              <dt>Pixels</dt>
              <dd id="medici-memory">-</dd>
            </div>
          </dl>

          <div id="medici-progress-wrap" class="medici-progress-wrap" hidden>
            <div class="medici-progress" aria-hidden="true">
              <div id="medici-progress-bar"></div>
            </div>
            <div class="medici-progress-text" id="medici-progress-text">Idle</div>
          </div>

          <div class="medici-actions medici-actions--run">
            <button id="medici-save" class="medici-button" type="button" hidden>Save full resolution</button>
            <button id="medici-stop" class="medici-button" type="button" hidden>Stop</button>
          </div>
        </section>

        <section id="medici-preview" class="medici-section medici-preview-section" hidden>
          <canvas id="medici-canvas" class="medici-canvas" width="1" height="1"></canvas>
          <div id="medici-output-actions" class="medici-actions medici-actions--output" hidden>
            <a id="medici-download" class="medici-button" href="#" aria-disabled="true"><span>Download</span><span id="medici-download-size" class="medici-download-size" hidden></span></a>
          </div>
        </section>

        <details id="medici-details" class="medici-section medici-details" hidden>
          <summary>Details</summary>
          <pre id="medici-log" class="medici-log">Ready.</pre>
        </details>
      </div>
"""


# ── Helpers ──

def slug(text):
    text = unicodedata.normalize("NFD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("'", "")).strip("-")


def fold(text):
    return unicodedata.normalize("NFD", text).encode("ascii", "ignore").decode().lower()


def ext(href):
    return ' target="_blank" rel="noopener noreferrer"' if href.startswith("http") else ""


def host(href):
    if href.startswith("/"):
        return "palmeirim.com" + href
    return href.split("://", 1)[-1].rstrip("/")


def links(items):
    rows = []
    for label, href in items:
        rows.append(
            f'<li><a href="{e(href)}"{ext(href)}><span class="links__icon" aria-hidden="true">→</span>'
            f"<span>{label}</span></a></li>"
        )
    return '<ul class="links">' + "".join(rows) + "</ul>"


def keys_hint(keys, touch):
    return (
        f'<p class="hint"><span class="hint--keys">{keys}</span>'
        f'<span class="hint--touch">{touch}</span></p>'
    )


def filter_line(table_id):
    return (
        f'<div class="filter js-filter" hidden><label class="chip" for="filter-{table_id}"><kbd>/</kbd>'
        f'<span class="chip__label">Filter</span></label><input class="filter__input" id="filter-{table_id}" '
        f'type="text" autocomplete="off" spellcheck="false" placeholder="Type to narrow the list. Esc clears."></div>'
    )


def section(title, body):
    return f'<section class="sec"><h2 class="sec__title">{title}</h2><div class="sec__body">{body}</div></section>'


def main_section(title, body):
    """For the pages in the menu, which shows where you are, so the title is only for screen readers."""
    return f'<section class="sec"><h1 class="sr-only">{title}</h1><div class="sec__body">{body}</div></section>'


def prose(paragraphs):
    return '<div class="prose">' + "".join(f"<p>{p}</p>" for p in paragraphs) + "</div>"


# ── Tables ──

def work_table():
    rows = []
    for name, role, desc, href in PROJECTS:
        s = slug(name)
        rows.append(
            f'<tr class="row xrow" data-slug="{s}">'
            f'<td class="nowrap"><button class="xrow__toggle" type="button" aria-expanded="false" aria-controls="project-{s}">{e(name)}</button></td>'
            f"<td>{e(role)}</td>"
            f'<td class="col-site">{e(host(href))}</td>'
            f"</tr>"
            f'<tr class="note" id="project-{s}" hidden><td colspan="3">{e(desc)} '
            f'<a href="{e(href)}"{ext(href)}>Open {e(host(href))}</a></td></tr>'
        )
    return (
        filter_line("work")
        + '<table class="tbl tbl--work"><thead><tr><th>Project</th><th>Role</th><th class="col-site">Site</th></tr></thead>'
        + '<tbody class="js-xtable">' + "".join(rows) + "</tbody></table>"
        + '<p class="empty js-empty" hidden>No projects match.</p>'
        + keys_hint(
            "<kbd>↑</kbd><kbd>↓</kbd> move · <kbd>↵</kbd> details · <kbd>esc</kbd> close · <kbd>/</kbd> filter",
            "Tap a project for details.",
        )
    )


def book_year(year):
    if not year:
        return ""
    return f"{-year} BC" if year < 0 else f"{year} AD" if year < 1000 else str(year)


# Icons, a dot to the pixel. In the Library: a bookmark for the book I'm reading, a closed
# one for books I've read, and a star for favourites.
MARKS = {
    "reading": """
.#########.
.#########.
.#########.
.#########.
.#########.
.#########.
.#########.
.####.####.
.###...###.
.##.....##.
.#.......#.""",
    "read": """
.#########.
.##.######.
.##.#...##.
.##.#...##.
.##.######.
.##.######.
.##.######.
.##.######.
.#########.
.#.......#.
.#########.""",
    "favourite": """
.....#.....
.....#.....
....###....
....###....
###########
.#########.
..#######..
...#####...
..#######..
..###.###..
.##.....##.""",
    "theme": """
...#####...
.#####..##.
.#####...#.
######....#
######....#
######....#
######....#
######....#
.#####...#.
.#####..##.
...#####...""",
}


def dots(rows, kind="mark"):
    runs = "".join(f"M{m.start()} {y}h{len(m[0])}v1h-{len(m[0])}z" for y, row in enumerate(rows) for m in re.finditer("#+", row))
    return f'<svg class="{kind}" viewBox="0 0 {len(rows[0])} {len(rows)}" aria-hidden="true"><path d="{runs}"/></svg>'


def pixels(name):
    return dots(MARKS[name].split())


def shelf_order():
    """Every book, with the ones I've read and my favourites, from /pick on the dev server."""
    picks = json.loads((ROOT / "data/library.json").read_text())
    read_ones, favourites = set(picks["read"]) - {slug(READING_NOW)}, set(picks["favourites"])
    assert read_ones | favourites <= {slug(b[0]) for b in BOOKS + OWNED}, "data/library.json has a book that isn't in the library"
    # On the shelf: the one I'm reading, my favourites, the others I've read, then the rest.
    shelf = sorted(BOOKS + OWNED, key=lambda b: (b[0] != READING_NOW, slug(b[0]) not in favourites, slug(b[0]) not in read_ones))
    return shelf, read_ones, favourites


def sheets():
    """The shelf's covers, in the table's order, side by side in a few pictures: a first
    one for what you see at once, then larger ones. Made again when a cover changes."""
    slugs = [s for s in (slug(b[0]) for b in shelf_order()[0]) if (ROOT / f"public/covers/{s}-small.png").exists()]
    counts = [min(24, len(slugs))]
    while sum(counts) < len(slugs):
        counts.append(min(34, len(slugs) - sum(counts)))
    seen = hashlib.sha256((ROOT / "scripts/build_sheets.py").read_bytes())
    for s in slugs:
        for size in ("small", "medium"):
            seen.update(s.encode() + (ROOT / f"public/covers/{s}-{size}.png").read_bytes())
    folder, key = ROOT / "public/covers/sheets", seen.hexdigest()[:16]
    counts = ",".join(map(str, counts))
    if not (folder / "key.txt").exists() or (folder / "key.txt").read_text().strip() != key:
        subprocess.run([sys.executable, "-I", ROOT / "scripts/build_sheets.py", key, counts, *slugs], check=True)
    return counts, {size: [asset(f"/public/covers/sheets/{size}-{n}.png") for n in range(1, counts.count(",") + 2)] for size in ("small", "medium")}


def books_table():
    shelf, read_ones, favourites = shelf_order()
    rows = []
    for i, (title, year, author, *note) in enumerate(shelf):
        s = slug(title)
        read = s in read_ones
        art, size = ROOT / f"public/covers/{s}-small.png", ""
        if art.exists():
            size = ' data-cover="%dx%d"' % struct.unpack(">II", art.read_bytes()[16:24])
            size += f' data-art="{asset(f"/public/covers/{s}.png")[-6:]}"'      # changes with the cover
        star = s in favourites
        state = "reading" if title == READING_NOW else "read" if read else ""
        says = ", ".join(["Reading now"] * (state == "reading") + ["Read"] * read + ["Favourite"] * star)
        marks = (pixels(state) if state else '<span class="mark"></span>') + (pixels("favourite") if star else "")
        mark = f'<span class="marks" title="{says}" aria-hidden="true">{marks}</span><span class="sr-only">{says}</span>' if says else ""
        rows.append(
            f'<tr class="row xrow" data-slug="{s}" data-i="{i}" data-year="{year or ""}" data-title="{e(title)}" data-author="{e(author)}"{size}{" data-reading" if state == "reading" else ""}{" data-read" if read else ""}{" data-favourite" if star else ""}>'
            f"<td>{book_year(year)}</td>"
            f'<td><button class="xrow__toggle" type="button" aria-expanded="false" aria-controls="book-{s}">{e(title)}<span class="by"> by {e(author)}</span></button></td>'
            f'<td class="col-author">{e(author)}</td>'
            f'<td class="col-read">{mark}</td>'
            f"</tr>"
            f'<tr class="note{"" if note else " note--empty"}" id="book-{s}" hidden><td colspan="4">{e("".join(note))}</td></tr>'
        )
    return (
        '<div class="sort" role="radiogroup" aria-label="Show books"><span class="sort__label">Show</span>'
        '<button type="button" role="radio" aria-checked="true" data-show="">All</button>'
        f'<button type="button" role="radio" aria-checked="false" data-show="read">Read {pixels("read")}</button>'
        f'<button type="button" role="radio" aria-checked="false" data-show="favourite">Favourites {pixels("favourite")}</button></div>'
        '<div class="sort" role="radiogroup" aria-label="Sort books"><span class="sort__label">Sort</span>'
        '<button type="button" role="radio" aria-checked="true" data-sort="shelf">Shelf</button>'
        '<button type="button" role="radio" aria-checked="false" data-sort="year">Year</button>'
        '<button type="button" role="radio" aria-checked="false" data-sort="title">Title</button>'
        '<button type="button" role="radio" aria-checked="false" data-sort="author">Author</button></div>'
        + filter_line("books")
        + '<table class="tbl tbl--books"><thead><tr><th>Year</th><th>Title</th><th class="col-author">Author</th><th class="col-read">Read</th></tr></thead>'
        + '<tbody class="js-xtable js-sortable">' + "".join(rows) + "</tbody></table>"
        + '<p class="empty js-empty" hidden>No books match.</p>'
        + keys_hint(
            "<kbd>↑</kbd><kbd>↓</kbd> move · <kbd>↵</kbd> open · <kbd>esc</kbd> close · <kbd>/</kbd> filter",
            "Tap a book to see its cover.",
        )
    )


def covers_picture():
    """Filled in by library.js. The table says all of this too, so it's hidden from screen readers."""
    counts, files = sheets()
    return (
        f'<div class="covers js-covers" aria-hidden="true" data-books="{counts}" data-small="{" ".join(files["small"])}" data-medium="{" ".join(files["medium"])}"><div class="covers__art">'
        '<div class="covers__shelf"></div><div class="covers__front"></div></div>'
        f'<p class="covers__what">{len(BOOKS + OWNED)} books</p></div>'
    )


def facts_table(rows):
    body = "".join(f"<tr><td>{e(a)}</td><td>{e(b)}</td></tr>" for a, b in rows)
    return f'<table class="tbl tbl--facts"><thead><tr><th>Feature</th><th>What it does</th></tr></thead><tbody>{body}</tbody></table>'


# ── Travels ──

COUNTRIES = json.loads((ROOT / "data/countries.json").read_text())  # from build_world.py


def asset(path):
    """The file's address, which changes with its contents. Browsers keep styles and
    scripts for hours, and would show a new page with the old ones."""
    return f"{path}?v={hashlib.sha256((ROOT / path[1:]).read_bytes()).hexdigest()[:8]}"


FLAGS = sorted(json.loads((ROOT / "data/flags.json").read_text())["flags"])      # in public/flags.png
CONTINENTS = json.loads((ROOT / "data/continents.json").read_text())  # from build_continents.py


def continents_table():
    names = list(CONTINENTS)
    total = {n: sum(c["continent"] == n for c in COUNTRIES.values()) for n in names}
    been = {n: sum(COUNTRIES[code]["continent"] == n for code, _ in PLACES) for n in names}
    most = max(total.values())
    rows = "".join(
        f'<tr class="row js-continent" data-continent="{n}">'
        f'<td class="nowrap"><button class="xrow__toggle" type="button" aria-pressed="false">{dots(CONTINENTS[n], "land")}{n}</button></td>'
        f'<td class="count">{been[n]}/{total[n]}</td>'
        f'<td><span class="tally" aria-hidden="true" style="--been:{been[n]};--total:{total[n]};--most:{most}"></span></td></tr>'
        for n in names
    )
    return (
        '<table class="tbl tbl--continents"><thead><tr><th>Continent</th><th>Been to</th><th>Countries</th></tr></thead>'
        f"<tbody>{rows}</tbody></table>"
    )


def places_table():
    rows = []
    for code, note in sorted(PLACES, key=lambda p: fold(COUNTRIES[p[0]]["name"])):
        c = COUNTRIES[code]
        s = slug(c["name"])
        flag = f'<canvas class="flag" data-i="{FLAGS.index(code)}" aria-hidden="true"></canvas>' if code in FLAGS else ""
        rows.append(
            f'<tr class="row xrow" data-slug="{s}" data-code="{code}" data-name="{e(c["name"])}" data-continent="{c["continent"]}">'
            f'<td><button class="xrow__toggle" type="button" aria-expanded="false" aria-controls="place-{s}">{flag}{e(c["name"])}</button></td>'
            f'<td class="nowrap">{c["continent"]}</td>'
            f"</tr>"
            f'<tr class="note" id="place-{s}" hidden><td colspan="2">{e(note)}</td></tr>'
        )
    return (
        '<div class="sort" role="radiogroup" aria-label="Sort countries"><span class="sort__label">Sort</span>'
        '<button type="button" role="radio" aria-checked="true" data-sort="name">Name</button>'
        '<button type="button" role="radio" aria-checked="false" data-sort="continent">Continent</button></div>'
        + filter_line("places")
        + '<table class="tbl tbl--places"><thead><tr><th>Country</th><th>Continent</th></tr></thead>'
        + '<tbody class="js-xtable js-sortable">' + "".join(rows) + "</tbody></table>"
        + '<p class="empty js-empty" hidden>No countries match.</p>'
        + keys_hint(
            "<kbd>↑</kbd><kbd>↓</kbd> move · <kbd>↵</kbd> find it on the globe · <kbd>esc</kbd> close · <kbd>/</kbd> filter",
            "Tap a country to find it on the globe.",
        )
    )


def world_figure():
    return (
        f'<div class="world js-world" data-flags="{asset("/public/flags.png")}" data-world="{asset("/data/world.json")}" data-shapes="{asset("/data/flags.json")}">'
        '<canvas class="world__canvas" role="img" aria-label="World map of the countries in the table on this page."></canvas>'
        '<div class="sort world__view" role="radiogroup" aria-label="View"><span class="sort__label">View</span>'
        '<button type="button" role="radio" aria-checked="true" data-view="globe">Globe</button>'
        '<button type="button" role="radio" aria-checked="false" data-view="map">Map</button></div>'
        "</div>"
    )


TRAVELS_BODY = (
    world_figure()
    + '<div class="travels">' + main_section("Travels", continents_table() + places_table()) + "</div>"
)


# ── Page template ──

NAV = [("about", "About", "/"), ("work", "Work", "/work"), ("library", "Library", "/library"), ("travels", "Travels", "/travels"), ("contact", "Contact", "/contact")]


def styles():
    """Both style sheets, without comments. They go in the page itself: small enough, and it can be shown as soon as it arrives."""
    css = "".join((ROOT / f"styles/{name}.css").read_text() for name in ("themes", "site"))
    css = re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", "", css, flags=re.S))
    return re.sub(r" ?([{};]) ?", r"\1", css).strip()


def script(name):
    """A script in the page itself, without comments, so the two always match. For a moment after a publish,
    Cloudflare can answer a new address with the old file, and keep it. Medici's is too large, and rarely changes."""
    code = (ROOT / f"scripts/{name}.js").read_text()
    if len(code) > 60000:
        return f'\n  <script src="{asset(f"/scripts/{name}.js")}" defer></script>'
    assert "</script" not in code and "<!--" not in code, f"{name}.js can't go in a page"
    return "\n  <script>\n" + re.sub(r"^[ \t]*//.*\n", "", code, flags=re.M).strip() + "\n  </script>"


# Screens whose pixels fit the larger engravings of the shelf's covers, and of the picture on About.
SHELF_FINE = "(resolution: 2dppx) or (resolution: 4dppx)"
ARMS_MEDIUM = "(resolution: 3dppx)"


# In the order T goes through them.
THEMES = re.findall(r'"([\w-]+)"', re.search(r"var THEMES = \[(.*?)\]", (ROOT / "scripts/site.js").read_text(), re.S)[1])
assert set(THEMES) == {"light", *re.findall(r"^html\.([\w-]+)", (ROOT / "styles/themes.css").read_text(), re.M)}, "site.js and themes.css have different themes"


def page(path, title, description, current, main, scripts=(), kind="", first=()):
    """`first` are the pictures and data it draws first, as (address, screens), so they arrive with the page and not after."""
    current_attr = ' aria-current="page"'
    nav = "".join(
        f'<a class="chip" href="{href}"{current_attr if key == current else ""}>'
        f'<kbd>{n}</kbd><span class="chip__label">{label}</span></a>'
        for n, (key, label, href) in enumerate(NAV, 1)
    )
    early = "".join(
        f'\n  <link rel="preload" href="{href}" ' + ('as="fetch" crossorigin' if ".json" in href else 'as="image"') + (f' media="{screens}"' if screens else "") + " />"
        for href, screens in first
    )
    canonical = SITE + ("/" if path == "index" else "/" + path)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{e(title)}</title>
  <meta name="description" content="{e(description)}" />
  <link rel="canonical" href="{canonical}" />
  <link rel="icon" href="/public/favicon.svg" type="image/svg+xml" />
  <style>{styles()}</style>
  <script>
    // The visit's theme, before anything shows: a random one, until you reload.
    (function (all) {{
      var t = null, nav = performance.getEntriesByType("navigation")[0];
      try {{ t = sessionStorage.getItem("theme"); }} catch (_e) {{}}
      if (all.indexOf(t) < 0 || nav && nav.type === "reload") {{
        all = all.filter(function (name) {{ return name !== t; }});
        t = all[Math.floor(Math.random() * all.length)];
        try {{ sessionStorage.setItem("theme", t); }} catch (_e) {{}}
      }}
      if (t !== "light") document.documentElement.className = t;
    }})("{" ".join(THEMES)}".split(" "));
  </script>{early}
  <script type="speculationrules">{{"prerender":[{{"where":{{"selector_matches":".nav a:not([aria-current])"}},"eagerness":"moderate"}}]}}</script>
</head>
<body>
  <header class="bar">
    <nav class="nav" aria-label="Pages">{nav}</nav>
    <button class="chip js-theme" type="button" aria-label="Next theme"><kbd>T</kbd><span class="chip__label">{pixels("theme")}</span></button>
  </header>

  <main class="page{kind and " page--" + kind}">
{main}
  </main>{"".join(map(script, ("site", *scripts)))}
</body>
</html>
"""


def intro(name, badge, paragraphs):
    tag = f' <span class="badge">{badge}</span>' if badge else ""
    ps = "".join(f"<p>{p}</p>" for p in paragraphs)
    return f'<section class="intro"><h1><span>{name}</span>{tag}</h1>{ps}</section>'


# The icon from skiv.com's logo, in the colour of the text.
SKIV = (
    '<svg class="skiv" viewBox="0 0 138 118" fill="none" stroke="currentColor" stroke-width="12" aria-hidden="true">'
    '<path d="M100.6 6L131.2 59L100.6 112H37.5L6.9 59L37.5 6H100.6Z"/><path d="M36.6 111V7L131.6 59L36.6 111Z" stroke-linejoin="bevel"/></svg>'
)


def about_body():
    arms = ""
    for name in ("cross", "crest"):
        aw, ah = struct.unpack(">II", (ROOT / f"public/{name}.png").read_bytes()[16:24])
        arms += f'<canvas style="--ratio:{aw / ah:.4f}" data-fine="{asset(f"/public/{name}.png")}" data-medium="{asset(f"/public/{name}-medium.png")}"></canvas>'
    text = f'<section class="intro"><h1 class="sr-only">Tomás Thor Palmeirim</h1>' + "".join(f"<p>{p}</p>" for p in [
        f'My name is Tomás Thor Palmeirim, <span class="whole">and I work at <a href="https://skiv.com" target="_blank" rel="noopener noreferrer">{SKIV}Skiv</a>.</span>',
        f'Say hello by <a href="mailto:{EMAIL}">email</a> or on <a href="https://x.com/0x_light" target="_blank" rel="noopener noreferrer">X</a>.',
    ]) + "</section>"
    return (
        text + '<div class="arms"><div class="arms__pair js-arms" role="img" '
        f'aria-label="The wolf cross from Foss in Iceland, and the Palmeirim coat of arms.">{arms}</div></div>'
    )


def tokens_picture(weeks=53):
    """The last year of data/tokens.json, made by build_tokens.py, from a Monday."""
    days = {date.fromisoformat(day): sum(tools.values()) for day, tools in json.loads((ROOT / "data/tokens.json").read_text()).items()}
    last = max(days)
    start = max(min(days), last - timedelta(weeks=weeks - 1))
    monday = start - timedelta(start.weekday())
    counts = [days.get(monday + timedelta(n), 0) for n in range((last - monday).days + 1)]
    total = f"{sum(counts) / 1e6:.0f}M"
    first = max(monday, min(days))
    since = f"{first.day} {first:%B}"
    return (
        '<figure class="tokens js-tokens"><div class="tokens__art">'
        f'<canvas role="img" aria-label="AI output tokens each day." '
        f'data-start="{monday}" data-days="{",".join(map(str, counts))}"></canvas></div>'
        f'<figcaption>{total} <span class="tokens__what">output tokens since {since}</span></figcaption></figure>'
    )


DIA_LINKS = [("Dia", "/dia"), ("Privacy policy", "/dia-privacy"), ("Terms of use", "/dia-terms"), ("Support", "/dia-support")]


def dia_page(path, title, heading, lead, body):
    others = [(label, href) for label, href in DIA_LINKS if href != "/" + path]
    main = (
        intro("Dia", "iOS · macOS", ["Notes, tasks, and calendar for iOS and macOS."])
        + section(heading, f"<p>{lead}</p>" + body + links(others))
    )
    return page(path, title, "Dia is a notes, tasks, and calendar app for iOS and macOS.", "work", main)


# From raven.py. raven.js draws it.
RAVEN = (
    f'<div class="raven"><canvas class="raven__canvas js-raven" data-raven="{asset("/public/raven.png")}"'
    ' role="img" aria-label="The raven Édouard Manet drew for Edgar Allan Poe’s poem, its wings spread."></canvas></div>'
)


PAGES = {
    "index": page(
        "index", "Tomás Thor Palmeirim",
        "Works at Skiv, in Lisbon. Projects, books, and how to get in touch.",
        "about", about_body(), scripts=("about",), kind="about",
        first=[(asset(f"/public/{name}{size}.png"), screens) for name in ("cross", "crest") for size, screens in (("", f"not {ARMS_MEDIUM}"), ("-medium", ARMS_MEDIUM))],
    ),
    "work": page(
        "work", "Work · Tomás Thor Palmeirim", "Things Tomás Thor Palmeirim has worked on.",
        "work", main_section("Work", work_table()) + tokens_picture(), scripts=("work",), kind="work",
    ),
    "library": page(
        "library", "Library · Tomás Thor Palmeirim", "Books Tomás Thor Palmeirim owns or has read.",
        "library", covers_picture() + main_section("Library", books_table()), scripts=("library",), kind="library",
        first=[(sheets()[1]["small"][0], f"not ({SHELF_FINE})"), (sheets()[1]["medium"][0], SHELF_FINE)],
    ),
    "travels": page(
        "travels", "Travels · Tomás Thor Palmeirim", "Places Tomás Thor Palmeirim has been.",
        "travels", TRAVELS_BODY, scripts=("globe", "travels"), kind="travels",
        first=[(asset("/data/world.json"), ""), (asset("/public/flags.png"), "")],
    ),
    "contact": page(
        "contact", "Contact · Tomás Thor Palmeirim", "How to reach Tomás Thor Palmeirim.",
        "contact", main_section(
            "Contact",
            '<ul class="links">'
            f'<li><a href="mailto:{EMAIL}"><span class="links__icon" aria-hidden="true">→</span><span>Write to {EMAIL}</span></a></li>'
            '<li><button class="js-copy" type="button"><span class="links__icon" aria-hidden="true">→</span><span class="js-copy-label">Copy my email address</span></button></li>'
            '<li><a href="https://x.com/0x_light" target="_blank" rel="noopener noreferrer"><span class="links__icon" aria-hidden="true">→</span><span>Follow me on X</span></a></li>'
            "</ul>",
        ) + RAVEN, scripts=("raven",), kind="contact", first=[(asset("/public/raven.png"), "")],
    ),
    "dia": page(
        "dia", "Dia · Notes, tasks, and calendar",
        "Dia is a notes, tasks, and calendar app for iOS and macOS with Google Calendar integration.",
        "work",
        intro("Dia", "iOS · macOS", [
            "Dia helps you write notes, plan tasks, and see your schedule in one place.",
            "Connect Google Calendar to view, create, edit, and manage calendar events alongside your scheduled tasks in one agenda.",
        ])
        + section("What Dia does", facts_table(DIA_FEATURES) + links(DIA_LINKS[1:])),
    ),
    "dia-privacy": dia_page("dia-privacy", "Privacy Policy · Dia", "Privacy policy", "Effective August 22, 2026.", prose(DIA_PRIVACY)),
    "dia-terms": dia_page("dia-terms", "Terms of Use · Dia", "Terms of use", "Effective August 22, 2026.", prose(DIA_TERMS)),
    "dia-support": dia_page("dia-support", "Support · Dia", "Support", "Questions, problems, or feedback.", prose(DIA_SUPPORT)),
    "medici": page(
        "medici", "Medici · Tomás Thor Palmeirim", "Save full-resolution images from zoomable web viewers.",
        "work",
        intro("Medici", "Web tool", ["Saves full-resolution images from zoomable web viewers. Paste the page or the image manifest."])
        + MEDICI_TOOL,
        scripts=("medici",),
    ),
    "404": page(
        "404", "Not found · Tomás Thor Palmeirim", "This page doesn't exist.", "",
        section("Not found", '<p>There is no page at this address.</p>' + links([("Go to the home page", "/")])),
    ),
}


def main():
    for name, html_text in PAGES.items():
        out = ROOT / f"{name}.html"
        out.write_text(html_text)
        print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
