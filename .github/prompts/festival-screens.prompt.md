---
description: "Design festival / utsav screens with the matching palette and photos"
agent: screen-art-director
argument-hint: "festival=diwali|annakut|guru-purnima|janmashtami|… date=YYYY-MM-DD"
---
Design the utsav screen set for: ${input:festival:festival id from config/themes/satsang.json and date}

Run `scripts/make-festival --festival <id>` (date + tithi come from the anirdesh utsav calendar). The look must come
from real photographs of past BAPS celebrations of this utsav — if the library has none for this festival, first run
`scripts/bapsla festival research <id> --years <last years>`. Each festival has its own creative centre format
(mosaic / medallion / hero / parampara art); try another with `--center` if it doesn't sing. Keep Bhagwan
Swaminarayan and Mahant Swami Maharaj the focus.
