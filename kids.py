"""Hand-picked family-friendly shows and films. These always come first in each folder; family.py adds more below them.
Format: "Title|year". Year is the first year it aired or came out."""
TV = {
 "cbbc": ("CBBC Favourites", """The Story of Tracy Beaker|2002;Tracy Beaker Returns|2010;The Dumping Ground|2013;Horrible Histories|2009;M.I. High|2007
The Sarah Jane Adventures|2007;The Worst Witch|1998;The Worst Witch|2017;Raven|2002;ChuckleVision|1987;The Basil Brush Show|2002;Young Dracula|2006
Dani's House|2008;4 O'Clock Club|2012;Hetty Feather|2015;Wolfblood|2012;Blue Peter|1958;The Next Step|2013;My Parents Are Aliens|1999;Bernard's Watch|1997
Malory Towers|2020;The Demon Headmaster|1996;The Queen's Nose|1995;Dick & Dom in da Bungalow|2002"""),
 "saturday": ("Saturday Morning", """Arthur|1996;Rugrats|1991;The Wild Thornberrys|1998;Hey Arnold!|1996;Recess|1997;Kim Possible|2002;Scooby Doo, Where Are You!|1969
What's New, Scooby-Doo?|2002;Pokémon|1997;The Powerpuff Girls|1998;Dexter's Laboratory|1996;Tom and Jerry|1940;Inspector Gadget|1983;DuckTales|1987;Danger Mouse|1981
Chip 'n' Dale Rescue Rangers|1989;Sabrina: The Animated Series|1999;Totally Spies!|2001;The Pink Panther Show|1969;Dennis the Menace|1996;Lizzie McGuire|2001
That's So Raven|2003;Sonic the Hedgehog|1993;Doug|1991;The Magic School Bus|1994"""),
 "cartoons": ("Cartoons", """Bluey|2018;Phineas and Ferb|2007;SpongeBob SquarePants|1999;Hilda|2018;Big City Greens|2018;The Loud House|2016;The Amazing World of Gumball|2011
We Bare Bears|2014;Craig of the Creek|2018;DuckTales|2017;Danger Mouse|2015;Dennis & Gnasher: Unleashed!|2017;Shaun the Sheep|2007;Peppa Pig|2004;Pip and Posy|2021
Hey Duggee|2014;The Deep|2015;Odd Squad|2014;Wallace & Gromit's Cracking Contraptions|2002;Moominvalley|2019"""),
 "magic": ("Magic & Adventure", """Miraculous: Tales of Ladybug & Cat Noir|2015;My Little Pony: Friendship Is Magic|2010;Gabby's Dollhouse|2021;Sofia the First|2012;Elena of Avalor|2016
Winx Club|2004;Tangled: The Series|2017;She-Ra and the Princesses of Power|2018;Avatar: The Last Airbender|2005;Carmen Sandiego|2019;Trollhunters: Tales of Arcadia|2016
Unicorn Academy|2023;LEGO Friends: The Next Chapter|2023;H2O: Just Add Water|2006;Spirit Riding Free|2017"""),
 "animals": ("Animals", """Deadly 60|2009;Octonauts|2010;Wild Kratts|2011;Andy's Wild Adventures|2012;Shaun the Sheep|2007;The Zoo|2017;Puppy Dog Pals|2017;PAW Patrol|2013
Meerkat Manor|2005;Pip Ahoy!|2014;Timmy Time|2009;Bluey|2018;Planet Earth|2006;Blue Planet II|2017"""),
 "learn": ("Make & Discover", """Art Attack|1990;Operation Ouch!|2012;Horrible Histories|2009;Brainchild|2018;The Magic School Bus Rides Again|2017;Numberblocks|2017
Art Ninja|2015;Nina and the Neurons|2007;Junior Bake Off|2011;Maddie's Do You Know?|2016;Emily's Wonder Lab|2020;Ask the StoryBots|2016;Mister Maker|2007"""),
}
FILM = {
 "disney": ("Disney & Pixar", """Moana|2016;Encanto|2021;Frozen|2013;Frozen II|2019;Tangled|2010;Zootopia|2016;Toy Story|1995;Toy Story 2|1999;Toy Story 3|2010;Finding Nemo|2003
Finding Dory|2016;Monsters, Inc.|2001;Monsters University|2013;Inside Out|2015;Inside Out 2|2024;Coco|2017;Luca|2021;Ratatouille|2007;The Incredibles|2004;Lilo & Stitch|2002
The Princess and the Frog|2009;Aladdin|1992;Beauty and the Beast|1991;The Little Mermaid|1989;The Lion King|1994;The Jungle Book|1967;Robin Hood|1973;The Aristocats|1970;Moana 2|2024"""),
 "funny": ("Funny Films", """Despicable Me|2010;Despicable Me 2|2013;Minions|2015;Sing|2016;Sing 2|2021;The Lego Movie|2014;Trolls|2016;Shrek|2001;Shrek 2|2004;Madagascar|2005
The Secret Life of Pets|2016;Cloudy with a Chance of Meatballs|2009;Chicken Run|2000;The Super Mario Bros. Movie|2023;Puss in Boots|2011;Kung Fu Panda|2008;Megamind|2010;The Boss Baby|2017
Shaun the Sheep Movie|2015;A Shaun the Sheep Movie: Farmageddon|2019;Early Man|2018"""),
 "adventure": ("Adventure Films", """Paddington|2014;Paddington 2|2017;Matilda|1996;Nanny McPhee|2005;How to Train Your Dragon|2010;How to Train Your Dragon 2|2014;Mary Poppins|1964
The Parent Trap|1998;Babe|1995;Night at the Museum|2006;Enchanted|2007;Wonka|2023;Charlie and the Chocolate Factory|2005;My Neighbor Totoro|1988;Ponyo|2008;Kiki's Delivery Service|1989
The Cat Returns|2002;Song of the Sea|2014;Peter Rabbit|2018;Dora and the Lost City of Gold|2019;Stuart Little|1999"""),
 "christmas": ("Christmas", """The Snowman|1982;Arthur Christmas|2011;The Polar Express|2004;Elf|2003;Klaus|2019;The Grinch|2018;The Muppet Christmas Carol|1992;Robin Robin|2021
The Gruffalo|2009;The Gruffalo's Child|2011;Stick Man|2015;Nativity!|2009;Home Alone|1990;A Charlie Brown Christmas|1965;Mickey's Once Upon a Christmas|1999;The Snowman and the Snowdog|2012
Shaun the Sheep: The Flight Before Christmas|2021;That Christmas|2024;The Santa Clause|1994"""),
}
def entries(block): return [(t.strip(), int(y)) for t, y in (e.rsplit("|", 1) for e in block.replace("\n", ";").split(";") if e.strip())]
