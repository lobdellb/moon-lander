# Prompt History

Verbatim user prompts/asks from the session that produced this project. Assistant replies, tool output, and environment metadata are intentionally omitted.

## 1

Is there a way to give you permission to do anything which requires changing files in the current directory?

## 2

I want to make a moon lander game in python, probably using pygame but I'm open minded to what you use. I want this to look like an ordinary piece of software, ie, has an entry point.
  Has tests. Uses uv for dependency management. I want you to do this while I"m working out, so please request approval for a bunch of generic commands you may want, like git, rg, ls, python, uv, pytest, etc. anything you think you would need. If you don't need I'll tell you.  As far as the game goes, I don't need it to be aesthetically incredible, should not be just two colors, a few colors.  The moon's surface should be randomly generated and have flat spots where you can land the lander. The whole thing works like a platformer, ie., 2D space where the game occurs. The moon lander will start on the left side of the screen with horizontal velocity and has keyboard controls which let you roll the lander left or right, which thus vectors the thrust to alter the vertical and horizantal velocity. The lander should roughly look like the apollo LEM with feet and stuff and be small compared to the screen. The dimensions of the screen should be roughly 800x600. There should be collision detection. The lander should need to make contact at some relatively slow/reasonable horizontal speed and a very slow vertical speed. THe lander's feet need to be flat to land successfully.  Something should happen to indicate that a landing was successful.  I want a finite supply of fuel and you loose if it runs out. You loose if you crash. The horizontal and verticle speed should be displayed on the screen, along with the thrust percentage and pitch angle of the crash. Some indicators of keyboard should be on the screen too.

## 3

How difficult would it be to make the window scalable, ie., can change the size of the window and it will restart and rebuild the screen based on the new dimensions?

## 4

Do it.

## 5

Sorry, doesn't work. When I try to resize, it instantly restarts the game and locks the size. It feels like the UI interaction needs to wait until I release the mouse button before it locks-in the new size. Can you do that?

## 6

Delete everything in __pycache__/ directory from git and then stage that.

## 7

Next, I want a new game feature:  I want the thrust control to modify the thrust level, ie., let's have 10 thrust levels 0....10 where 0 is 0% and 10 is 100%. I want the size of the flame thingy to give some indication of the thrust level as well as showing the threst % in the heads up display. To be clear, we should be thrusting even when I'm not pressing the thrust button, it should thrust at whatever the thrust level is set for.

## 8

add any directory called __pycache__/ to .gitignore

## 9

Two more edits:

## 10

Edit 1) Make it so the craft can rotate in 360 degrees.  Edit 2) Make it so the game doesn't end when fuel runs, out, rather let the game end when the craft crashes.  Another edit 3) If you exit the screen to the right, I want the craft to wrap around and come out of the left side of the screen, and vise versa.

## 11

Add this remote and push everything up to github. Note: You'll have to do something because the local git repo has different history: git@github.com:lobdellb/moon-lander.git

## 12

Could you write a more complete design doc for this in DESIGN.md and also be a little more thorough describing your understanding of the ask I gave in README.md?  Also, can you document in README.md roughly the set of prompts/asks which led to the current result?

## 13

What would it take to add some sort of explosion animation when a crash occurs?

## 14

Do it.

## 15

Can we make the explosion animation so that the spacecraft appears to splatter, ie., pieces of it fly around?  Doesn't have to be exact pieces of the spacecraft shape.

## 16

Okay, what would it take to make a simulated sound for the rocket firing?  Something like noise or something which is otherwise easy to generate and sounds rocket-ey? The volume of the rocket should be proportional to throttle.

## 17

Do it.

## 18

Can you update the readme with the last few prompts?

## 19

Is it possible for you to drop the exact prompts into this repo as PROMPTS.md ?
