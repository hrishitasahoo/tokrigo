# TokriGo

A small game where you drive a grocery van on a busy road. Pick up groceries, avoid autos, buses, scooters and cows, and try not to break your stuff.

I made it with Python and pygame-ce. Scores are saved using SQLite.

## How to run

```
pip install -r requirements.txt
python main.py
```

## Controls

- Left / Right: change lane
- H: horn (has a 3 second cooldown)
- P: pause
- R: restart
- Esc: pause or go back

## Rules

Veggies give 10 points, bread 15, milk 20 and eggs 30. You have 4 hearts. Every crash takes one heart and breaks some of your groceries, and only the unbroken ones count in your score.

Chai slows traffic for 5 seconds. Bubble wrap saves your groceries in the next crash.

## Tests

```
pytest
```
