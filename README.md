# 🚀 Lunar Lander

Een moderne remake van het klassieke Lunar Lander spel uit de jaren '80, gemaakt met Python en Pygame.

## 📋 Vereisten

- Python 3.7 of hoger
- Pygame library

## 🔧 Installatie

1. Zorg dat Python geïnstalleerd is op je systeem
2. Installeer Pygame via pip:

```bash
pip install pygame
```

## 🎮 Het Spel Starten

Voer het volgende commando uit in de terminal:

```bash
python lunar_lander.py
```

## 🕹️ Besturing

- **SPATIEBALK** - Stuwraket activeren
- **PIJL LINKS** - Roteer naar links
- **PIJL RECHTS** - Roteer naar rechts
- **R** - Herstarten na game over

## 🎯 Doel van het Spel

Land je maanlander veilig op een van de drie landingsplatforms. Elk platform heeft een verschillende score-waarde:

- **Centrale platform** (midden): 500 punten
- **Linker platform**: 300 punten  
- **Rechter platform**: 300 punten

## ⚠️ Landingsvereisten

Voor een succesvolle landing moet je:

1. **Snelheid < 2.0** - Land niet te snel!
2. **Hoek < 15°** - Zorg dat je lander bijna recht staat
3. **Brandstof beheren** - Je hebt 1000 eenheden brandstof

## 🏆 Score Systeem

Je score wordt bepaald door:
- **Platform punten** - Waarde van het platform waarop je landt
- **Snelheids bonus** - Hoe zachter je landt, hoe meer bonus
- **Brandstof bonus** - Overgebleven brandstof wordt toegevoegd aan je score

## 📊 HUD Uitleg

Linksboven zie je:
- **Fuel** - Resterende brandstof
- **Speed** - Je huidige snelheid
- **Altitude** - Hoogte boven het oppervlak
- **Angle** - Hoek van je lander

Rechtsboven zie je:
- **Score** - Je huidige score
- **Groene cirkel** - Snelheid is veilig voor landing
- **Rode cirkel** - Snelheid/hoek is te hoog!

## 💡 Tips

1. Begin met rotaties oefenen voordat je stuwkracht gebruikt
2. Gebruik korte stoten van de stuwraket in plaats van continu gas
3. Probeer een verticale descent (recht naar beneden) te maken
4. Let op je brandstof - je kunt zonder brandstof niet meer sturen!
5. Het centrale platform geeft de meeste punten maar is moeilijker te bereiken

## 🎨 Features

- Realistische physics met zwaartekracht en momentum
- Mooie particle effects voor stuwraket en crashes
- Twinklende sterren in de achtergrond
- Real-time indicators voor veilige landing
- Visuele feedback bij crashes en succesvolle landingen
- Score systeem met bonussen

## 🛠️ Technische Details

- **Game Engine**: Pygame
- **FPS**: 60
- **Schermresolutie**: 1000x800 pixels
- **Physics**: Custom physics engine met realistische zwaartekracht

## 📝 Mogelijke Uitbreidingen

Ideeën om het spel verder uit te breiden:
- Meerdere levels met verschillende moeilijkheidsgraden
- Obstakels zoals rotsen en kraters
- Wind effecten
- Multiplayer modus
- Highscore lijst
- Verschillende lander types met verschillende eigenschappen
- Sound effects en achtergrondmuziek

Veel plezier met het spel! 🌙
