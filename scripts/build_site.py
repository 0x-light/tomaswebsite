#!/usr/bin/env python3
"""Builds the site's pages from the content below.

Edit the lists (projects, books) or a page's copy here, then run:

    python3 scripts/build_site.py

It writes index.html, work.html, library.html, travels.html, contact.html, the Dia pages,
medici.html, and 404.html at the repo root. Styles live in styles/site.css,
behaviour in scripts/site.js; run this after changing them too, so browsers
fetch them again. The writing/ pages are not generated.
"""

import base64
import hashlib
import html
import json
import re
import struct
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
# Books with a note. The rest are in OWNED.
BOOKS = [
    # title, year, author, note
    ("The Unconsoled", 1995, "Kazuo Ishiguro", "A famous pianist arrives in a Central European city to give a concert, with no memory of what he has agreed to."),
    ("Medieval Europe", 2016, "Chris Wickham", "A history of Europe from 500 to 1500, told through how power was held, shared, and lost."),
    ("Swann's Way", 1913, "Marcel Proust", "The first volume of In Search of Lost Time. A childhood in Combray, and Swann's long, jealous love for Odette."),
    ("Chess Story", 1942, "Stefan Zweig", "On a liner to Buenos Aires, the world chess champion meets a passenger who learned the game alone in a Gestapo cell."),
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
    ("Train Dreams", 2002, "Denis Johnson", "The life of a railway worker in the American West, before and after a wildfire takes his wife and daughter."),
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
    # title, year, author
    ("Mr Five Per Cent", 2019, "Jonathan Conlin"),
    ("Necronomicon: The Best Weird Tales", 2008, "H. P. Lovecraft"),
    ("Orbital Shadows", None, "Paul Wrighter"),
    ("The Diversity of Life", 1992, "Edward O. Wilson"),
    ("Selected Short Stories", 1962, "William Faulkner"),
    ("A View from the Bridge / All My Sons", 1955, "Arthur Miller"),
    ("The Time Machine", 1895, "H. G. Wells"),
    ("Unqualified Reservations, Volume 1", 2023, "Curtis Yarvin"),
    ("Solaris", 1961, "Stanisław Lem"),
    ("Death of a Salesman", 1949, "Arthur Miller"),
    ("The Grapes of Wrath", 1939, "John Steinbeck"),
    ("A Sport and a Pastime", 1967, "James Salter"),
    ("The Three-Body Problem", 2008, "Cixin Liu"),
    ("The Dark Forest", 2008, "Cixin Liu"),
    ("Death's End", 2010, "Cixin Liu"),
    ("Atomic Habits", 2018, "James Clear"),
    ("Smarter Faster Better", 2016, "Charles Duhigg"),
    ("Nuclear War", 2024, "Annie Jacobsen"),
    ("In Patagonia", 1977, "Bruce Chatwin"),
    ("A Tale of Two Cities", 1859, "Charles Dickens"),
    ("The Sagas of Icelanders", 2000, "Various"),
    ("Moby-Dick", 1851, "Herman Melville"),
    ("Remembrance of Things Past, Volume 3", 1927, "Marcel Proust"),
    ("For Whom the Bell Tolls", 1940, "Ernest Hemingway"),
    ("The Divine Comedy", 1321, "Dante Alighieri"),
    ("Atlas Shrugged", 1957, "Ayn Rand"),
    ("The Magic Mountain", 1924, "Thomas Mann"),
    ("The Feast of the Goat", 2000, "Mario Vargas Llosa"),
    ("Oracle Night", 2003, "Paul Auster"),
    ("Antifragile", 2012, "Nassim Nicholas Taleb"),
    ("The Club of Queer Trades", 1905, "G. K. Chesterton"),
    ("The Snow Leopard", 1978, "Peter Matthiessen"),
    ("Patagonia Express", 1995, "Luis Sepúlveda"),
    ("Siddhartha", 1922, "Hermann Hesse"),
    ("Field Guide to Mammals of North America", 2006, "Fiona A. Reid"),
    ("Dubliners", 1914, "James Joyce"),
    ("The Man Who Was Thursday", 1908, "G. K. Chesterton"),
    ("Ways of Escape", 1980, "Graham Greene"),
    ("The Comedians", 1966, "Graham Greene"),
    ("Meditations on First Philosophy", 1641, "René Descartes"),
    ("Short Stories", 1946, "Nathaniel Hawthorne"),
    ("A Quiet Place", 1975, "Seichō Matsumoto"),
    ("Ideologias Políticas", 1964, "Adriano Moreira"),
    ("Aesop's Fables", -600, "Aesop"),
    ("Design as Art", 1966, "Bruno Munari"),
    ("The Great Gatsby", 1925, "F. Scott Fitzgerald"),
    ("In Cold Blood", 1966, "Truman Capote"),
    ("Palmeirim de Inglaterra", 1567, "Francisco de Morais"),
    ("Liar's Poker", 1989, "Michael Lewis"),
    ("The Complete Fables", -600, "Aesop"),
    ("Complete Short Stories", 2005, "Graham Greene"),
    ("Resurrection", 1899, "Leo Tolstoy"),
    ("The Inferno", 1314, "Dante Alighieri"),
    ("Invisible Cities", 1972, "Italo Calvino"),
    ("Stoner", 1965, "John Williams"),
    ("The Conquest of New Spain", 1632, "Bernal Díaz del Castillo"),
    ("Zen and the Art of Motorcycle Maintenance", 1974, "Robert M. Pirsig"),
    ("Gravity's Rainbow", 1973, "Thomas Pynchon"),
    ("Extraordinary Popular Delusions and the Madness of Crowds", 1841, "Charles Mackay"),
    ("The Complete Calvin and Hobbes", 2005, "Bill Watterson"),
    ("Nathan Never 94: La dama di ghiaccio", 1999, "Sergio Bonelli Editore"),
    ("Surely You're Joking, Mr. Feynman!", 1985, "Richard P. Feynman"),
    ("Rupert of Hentzau", 1898, "Anthony Hope"),
    ("Devil House", 2022, "John Darnielle"),
    ("Xenosystems", 2024, "Nick Land"),
    ("Just Kids", 2010, "Patti Smith"),
    ("Preface to Plato", 1963, "Eric A. Havelock"),
    ("Mainstream", 2010, "Frédéric Martel"),
    ("Journey to the End of the Night", 1932, "Louis-Ferdinand Céline"),
    ("The Book of Palms", 2010, "Carl Friedrich Philipp von Martius"),
    ("Bosch: The Complete Works", 2013, "Stefan Fischer"),
    ("Enciclopédia Luso-Brasileira de Cultura, Volume 14", None, "Editorial Verbo"),
    ("The Republic", -375, "Plato"),
    ("Titan", 1998, "Ron Chernow"),
    ("Within a Budding Grove", 1919, "Marcel Proust"),
    ("The Guermantes Way", 1920, "Marcel Proust"),
    ("Sodom and Gomorrah", 1921, "Marcel Proust"),
    ("The Captive & The Fugitive", 1923, "Marcel Proust"),
    ("Time Regained", 1927, "Marcel Proust"),
    ("East of Eden", 1952, "John Steinbeck"),
    ("Emperor of Rome", 2023, "Mary Beard"),
    ("The Diamond as Big as the Ritz", 1922, "F. Scott Fitzgerald"),
    ("A Big Boy Did It and Ran Away", 2001, "Christopher Brookmyre"),
    ("The Lean Startup", 2011, "Eric Ries"),
    ("The Earthsea Quartet", 1993, "Ursula K. Le Guin"),
    ("As Vidas Paralelas de Sherlock Holmes, Segunda Parte", None, "Joel Lima"),
    ("A Caribbean Mystery", 1964, "Agatha Christie"),
    ("Tales from Hans Andersen", 1978, "Hans Christian Andersen"),
    ("The Art of Tim Burton", 2009, "Leah Gallo"),
    ("Calouste Gulbenkian: Coleccionador", 1969, "José de Azeredo Perdigão"),
    ("The 2001 File", 2015, "Christopher Frayling"),
    ("Hiero's Journey", 1973, "Sterling E. Lanier"),
    ("Faust I", 1808, "Johann Wolfgang von Goethe"),
    ("Faust II", 1832, "Johann Wolfgang von Goethe"),
    ("Death of a Harvard Freshman", 1984, "Victoria Silver"),
    ("O Mandarim", 1880, "Eça de Queirós"),
    ("Survival Tips", 2002, "Clive Johnson"),
    ("Os Lusíadas", 1572, "Luís de Camões"),
    ("World Order", 2014, "Henry Kissinger"),
    ("Twenty Chickens for a Saddle", 2008, "Robyn Scott"),
    ("1587, A Year of No Significance", 1981, "Ray Huang"),
    ("The Unbearable Lightness of Being", 1984, "Milan Kundera"),
    ("East of West, Volume 1", 2013, "Jonathan Hickman"),
    ("Macbeth", 1606, "William Shakespeare"),
    ("King Lear", 1606, "William Shakespeare"),
    ("Metamorphoses", 8, "Ovid"),
    ("The Complete Writings", -300, "Zhuangzi"),
    ("Lord Jim", 1900, "Joseph Conrad"),
    ("Typhoon and Other Stories", 1903, "Joseph Conrad"),
    ("Absalom, Absalom!", 1936, "William Faulkner"),
    ("The Sacred and the Profane", 1957, "Mircea Eliade"),
    ("Beware of Pity", 1939, "Stefan Zweig"),
    ("The Selected Works of T. S. Spivet", 2009, "Reif Larsen"),
    ("Cross-Sections: Castle", 1994, "Stephen Biesty"),
    ("The Way Things Work", 1988, "David Macaulay"),
    ("More Incredible Cross-Sections", 1996, "Stephen Biesty"),
    ("Cross-Sections: Man-of-War", 1993, "Stephen Biesty"),
    ("Incredible Cross-Sections of Everything", 1997, "Stephen Biesty"),
    ("Incredible Cross-Sections", 1992, "Stephen Biesty"),
    ("Exploring Space", 2017, "Martin Jenkins"),
    ("Memorial de Aires", 1908, "Machado de Assis"),
    ("2666", 2004, "Roberto Bolaño"),
    ("Mammoth Science", 2020, "David Macaulay"),
    ("Castle", 1977, "David Macaulay"),
    ("Dinotopia", 1992, "James Gurney"),
    ("Mammoth Math", 2022, "David Macaulay"),
    ("Cathedral", 1973, "David Macaulay"),
    ("Don Quixote", 1605, "Miguel de Cervantes"),
    ("Lello Universal", None, "José Lello and Edgar Lello"),
    ("Blood Meridian", 1985, "Cormac McCarthy"),
    ("The Brothers Karamazov", 1880, "Fyodor Dostoevsky"),
    ("When China Rules the World", 2009, "Martin Jacques"),
    ("Independent People", 1934, "Halldór Laxness"),
    ("Touchpoints: Birth to Three", 1992, "T. Berry Brazelton"),
    ("The World of Peter Rabbit", 1902, "Beatrix Potter"),
    ("The Structure of Scientific Revolutions", 1962, "Thomas S. Kuhn"),
    ("Arsène Lupin versus Herlock Sholmès", 1908, "Maurice Leblanc"),
    ("Confessions of Felix Krull", 1954, "Thomas Mann"),
    ("Nineteen Eighty-Four", 1949, "George Orwell"),
    ("Our Little Adventures", 2020, "Tabitha Paige"),
    ("How It Works: The Baby", 2017, "Jason Hazeley and Joel Morris"),
    ("Winnie-the-Pooh: The Complete Collection", 1926, "A. A. Milne"),
    ("Ricky, Rocky and Ringo Go to the Moon", 1986, "Mauri Kunnas"),
    ("Confessions", 400, "Saint Augustine"),
    ("The War of the Peloponnesians and the Athenians", -400, "Thucydides"),
    ("Breakneck", 2025, "Dan Wang"),
    ("Beautiful Book Designs", 2016, "Hiroshi Unno"),
    ("2001: A Space Odyssey", 1968, "Arthur C. Clarke"),
    ("The Leopard", 1958, "Giuseppe Tomasi di Lampedusa"),
    ("If on a Winter's Night a Traveller", 1979, "Italo Calvino"),
    ("Beautiful Star", 1962, "Yukio Mishima"),
    ("So Long, See You Tomorrow", 1980, "William Maxwell"),
    ("Pale Fire", 1962, "Vladimir Nabokov"),
    ("Tokyo Express", 1958, "Seichō Matsumoto"),
    ("One Hundred Years of Solitude", 1967, "Gabriel García Márquez"),
    ("Game Theory: A Very Short Introduction", 2007, "Ken Binmore"),
    ("A Fortunate Man", 1904, "Henrik Pontoppidan"),
    ("Risk: A Very Short Introduction", 2011, "Baruch Fischhoff and John Kadvany"),
    ("From Third World to First", 2000, "Lee Kuan Yew"),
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


# Icons, a dot to the pixel. In the Library: a clock for the book I'm reading, a closed
# one for books I've read, and a star for favourites.
MARKS = {
    "reading": """
...#####...
..#.....#..
.#...#...#.
#....#....#
#....#....#
#....###..#
#.........#
#.........#
.#.......#.
..#.....#..
...#####...""",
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
}


def dots(rows, kind="mark"):
    runs = "".join(f"M{m.start()} {y}h{len(m[0])}v1h-{len(m[0])}z" for y, row in enumerate(rows) for m in re.finditer("#+", row))
    return f'<svg class="{kind}" viewBox="0 0 {len(rows[0])} {len(rows)}" aria-hidden="true"><path d="{runs}"/></svg>'


def pixels(name):
    return dots(MARKS[name].split())


def books_table():
    picks = json.loads((ROOT / "data/library.json").read_text())      # from /pick on the dev server
    read_ones, favourites = set(picks["read"]) - {slug(READING_NOW)}, set(picks["favourites"])
    assert read_ones | favourites <= {slug(b[0]) for b in BOOKS + OWNED}, "data/library.json has a book that isn't in the library"
    # On the shelf: the one I'm reading, my favourites, the others I've read, then the rest.
    shelf = sorted(BOOKS + OWNED, key=lambda b: (b[0] != READING_NOW, slug(b[0]) not in favourites, slug(b[0]) not in read_ones))
    rows = []
    for i, (title, year, author, *note) in enumerate(shelf):
        s = slug(title)
        read = s in read_ones
        art = ROOT / f"public/covers/{s}-small.png"
        size = ' data-cover="%dx%d"' % struct.unpack(">II", art.read_bytes()[16:24]) if art.exists() else ""
        star = s in favourites
        state = "reading" if title == READING_NOW else "read" if read else ""
        says = ", ".join(["Reading now"] * (state == "reading") + ["Read"] * read + ["Favourite"] * star)
        marks = (pixels(state) if state else '<span class="mark"></span>') + (pixels("favourite") if star else "")
        mark = f'<span class="marks" title="{says}" aria-hidden="true">{marks}</span><span class="sr-only">{says}</span>' if says else ""
        rows.append(
            f'<tr class="row xrow" data-slug="{s}" data-i="{i}" data-year="{year or ""}" data-title="{e(title)}" data-author="{e(author)}"{size}{" data-read" if read else ""}{" data-favourite" if star else ""}>'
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
    return (
        '<div class="covers js-covers" aria-hidden="true"><div class="covers__art">'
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
        f'<div class="world js-world" data-flags="{asset("/public/flags.png")}">'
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


def mask(name):
    """A picture in the page itself, so it's there from the first moment."""
    return "url(data:image/png;base64," + base64.b64encode((ROOT / f"public/{name}.png").read_bytes()).decode() + ")"


# The wolf cross from Foss, for Thor, and the Palmeirim arms. See cross.py and crest.py.
LOGO = (
    '<a class="logo" href="/" aria-label="Home">'
    f'<span class="logo__cross" style="--art:{mask("cross-small")}"></span>'
    f'<span class="logo__crest" style="--art:{mask("crest-small")}"></span></a>'
)


def page(path, title, description, current, main, scripts=(), kind=""):
    current_attr = ' aria-current="page"'
    nav = "".join(
        f'<a class="chip" href="{href}"{current_attr if key == current else ""}>'
        f'<kbd>{n}</kbd><span class="chip__label">{label}</span></a>'
        for n, (key, label, href) in enumerate(NAV, 1)
    )
    extra = "".join(f'\n  <script src="{asset(s)}" defer></script>' for s in scripts)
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
  <link rel="stylesheet" href="{asset("/styles/themes.css")}" />
  <link rel="stylesheet" href="{asset("/styles/site.css")}" />
  <script>
    // Apply the visit's theme before first paint.
    try {{
      var t = sessionStorage.getItem("theme") || localStorage.getItem("theme");
      if (t && t !== "light") document.documentElement.className = t;
    }} catch (_e) {{}}
  </script>
</head>
<body>
  <header class="bar">
    <nav class="nav" aria-label="Pages">{LOGO}{nav}</nav>
  </header>

  <main class="page{kind and " page--" + kind}">
{main}
  </main>

  <footer class="foot">
    <span class="foot__tools">
      <button class="foot__set js-theme" type="button"><span class="chip"><kbd>T</kbd><span class="chip__label">Theme</span></span><span class="js-theme-name">light</span></button>
    </span>
  </footer>

  <script src="{asset("/scripts/site.js")}" defer></script>{extra}
</body>
</html>
"""


def intro(name, badge, paragraphs):
    tag = f' <span class="badge">{badge}</span>' if badge else ""
    ps = "".join(f"<p>{p}</p>" for p in paragraphs)
    return f'<section class="intro"><h1><span>{name}</span>{tag}</h1>{ps}</section>'


CLOCK = '<span>Lisbon</span> <span><span class="js-time">--:--</span><span class="js-temp"></span></span>'


# The icon from skiv.com's logo, in the colour of the text.
SKIV = (
    '<svg class="skiv" viewBox="0 0 138 118" fill="none" stroke="currentColor" stroke-width="12" aria-hidden="true">'
    '<path d="M100.6 6L131.2 59L100.6 112H37.5L6.9 59L37.5 6H100.6Z"/><path d="M36.6 111V7L131.6 59L36.6 111Z" stroke-linejoin="bevel"/></svg>'
)


def about_body():
    author = next(b[2] for b in BOOKS if b[0] == READING_NOW)
    cover = slug(READING_NOW)
    pick = json.loads((ROOT / "data/covers.json").read_text())[cover]
    w, h = struct.unpack(">II", (ROOT / f"public/covers/{cover}.png").read_bytes()[16:24])
    book = (
        f'<a class="book js-book" href="/library#{cover}" data-cover="/public/covers/{cover}.png?v={pick}">'
        f'<canvas class="book__cover" style="--ratio:{w / h:.3f}" aria-hidden="true"></canvas>{e(READING_NOW)}</a>'
    )
    arms = ""
    for name in ("cross", "crest"):
        aw, ah = struct.unpack(">II", (ROOT / f"public/{name}.png").read_bytes()[16:24])
        arms += f'<canvas style="--ratio:{aw / ah:.4f}" data-fine="{asset(f"/public/{name}.png")}" data-medium="{asset(f"/public/{name}-medium.png")}"></canvas>'
    text = f'<section class="intro"><h1>I’m Tomás Thor Palmeirim.</h1> ' + "".join(f"<p>{p}</p>" for p in [
        f'I work on product at <a class="book" href="https://skiv.com" target="_blank" rel="noopener noreferrer">{SKIV}Skiv</a>.',
        f"I’m currently reading {book} by {e(author)}.",
        f'<a href="mailto:{EMAIL}">Write to me</a> or <a href="https://x.com/0x_light" target="_blank" rel="noopener noreferrer">follow me on X</a>.',
    ]) + "</section>"
    return (
        text + '<div class="about__side js-side">'
        '<canvas class="daylight" role="img" aria-label="A globe showing where it is day and night now, with Lisbon marked."></canvas>'
        f'<p class="daylight__label" hidden>{CLOCK}</p>'
        f'<canvas class="cover about__cover" style="--ratio:{w / h:.3f}" aria-hidden="true" hidden></canvas>'
        f'<div class="about__arms" aria-hidden="true" hidden>{arms}</div></div>'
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


PAGES = {
    "index": page(
        "index", "Tomás Thor Palmeirim",
        "Product at Skiv, in Lisbon. Projects, books, and how to get in touch.",
        "about", about_body(), scripts=("/scripts/globe.js", "/scripts/about.js"), kind="about",
    ),
    "work": page(
        "work", "Work · Tomás Thor Palmeirim", "Things Tomás Thor Palmeirim has worked on.",
        "work", main_section("Work", work_table()) + tokens_picture(), scripts=("/scripts/work.js",), kind="work",
    ),
    "library": page(
        "library", "Library · Tomás Thor Palmeirim", "Books Tomás Thor Palmeirim owns or has read.",
        "library", main_section("Library", books_table()) + covers_picture(), scripts=("/scripts/library.js",), kind="library",
    ),
    "travels": page(
        "travels", "Travels · Tomás Thor Palmeirim", "Places Tomás Thor Palmeirim has been.",
        "travels", TRAVELS_BODY, scripts=("/scripts/globe.js", "/scripts/travels.js"), kind="travels",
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
        ),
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
        scripts=("/scripts/medici.js",),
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
