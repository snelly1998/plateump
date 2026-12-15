# Behind the Plate

A baseball umpire career game. Call balls and strikes, work the bases, handle arguments, and climb from Rookie ball to the majors.

## Play

It is a single static page. Open `index.html` in a browser, or host this folder on any static web host (the 3D graphics load Three.js from cdnjs, so an internet connection is needed).

## Deploying to Hostinger

In hPanel go to Websites > Manage > Advanced > Git, add this repository with branch `main`, leave the install directory empty so it deploys to `public_html`, and press Deploy. Add the auto-deploy webhook URL from that page to this repository's Settings > Webhooks so every push redeploys the site.

## Credits and licenses

Everything in the game is fictional: team names, cities, leagues, players, sponsors and logos are invented and not affiliated with any real league or team.

- Player and catcher models: Microsoft Rocketbox avatar library (Male_Adult_08), MIT license. See `assets/batter/LICENSE-rocketbox.txt`. The uniforms, catcher's gear and mitt were made for this game.
- Fallback body mesh: Quaternius Universal Base Characters and the MakeHuman base mesh, both CC0.
- Field textures and sky: ambientCG and Poly Haven, CC0.
- Fonts: Oswald and Inter from Google Fonts, SIL Open Font License.
- 3D engine: three.js, MIT license.
