DEAD BATTERIES @VERSION@
Six grown adults. One enormous table. No insurance.

START
  Unpack the whole folder, then run DeadBatteries.exe.
  Windows does not know this program yet and may show a blue window: More info, Run anyway.
  Needs Windows 10 or 11 (64 bit) and a graphics card with Vulkan.
  The very first start takes up to a minute: the graphics card has to learn everything once. After that it takes seconds.

KEYS                          Keyboard and mouse     Gamepad
  Drive                       W A S D                RT, LT, left stick
  Jump, jump again, flip      Space                  A
  Nitro, also in the air      Shift                  B
  Drift (hold), roll in air   Ctrl                   X
  Slam down, in the air       E                      Y           (needs a Manhole Cover from the shop, or a certain hat)
  Gun / special               Left / right button    RB / LB
  Show the others something   Q                      D-pad up
  Who carries what            Tab                    View
  Ready, in a break           R                      D-pad right
  Chat                        Enter

  In a fist fight
  Punch, big punch (hold)     Left / right button    X / Y
  Kick / headbutt             F / E                  B / RB
  Block (hold)                Shift                  LB
  Dodge                       Space                  A
  Block at the last moment and the other one stands there wide open. Arms in front of the face do nothing against kicks
  and headbutts: get out of the way of those.
  All of it can be changed under Settings.

GOOD TO KNOW
  Who drives off the table has the car in their hand again and puts it down where they like. It costs a little health.
  Too hard, too easy? Whoever hosts can change the health and damage of both sides in the lobby, under HOUSE RULES.
  Speeds are shown in km/h; Settings, Game has miles.

PLAYING OVER THE INTERNET
  1. One of you picks HOST A TABLE and sends the others the green code.
  2. The others pick JOIN A TABLE and type or paste the code. That is all: no addresses, nothing to set on the router.
  Everybody needs the same version of the game. If Windows asks about the firewall, allow it.
  On the same home network the table also shows up in the list by itself.
  Empty chairs can be filled with bots, and people can sit down while a run is going.

  If it does not work:
  - Let the other one host. Sometimes only one of two routers is difficult.
  - The menu tells the host what kind of router it found. A few connections (some mobile and dormitory networks) hand out
    a new number for every visitor. If both of you have one of those, no direct way exists. Then either forward UDP port
    27115 to the host's computer in the router's settings, or use a private network program such as Tailscale and type
    the host's address there instead of the code.

  What the game talks to while a table is open:
  - A public STUN server of Cloudflare or Google, to find out what your router looks like from outside.
  - Three public message boards (broker.emqx.io, broker.hivemq.com, test.mosquitto.org), where host and guest leave each
    other a note about how to be reached. The notes are encrypted with the code; without the code they cannot be read.
  - After that only the players' computers talk to each other. As in every game without servers of its own, the people at
    your table can find out your internet address, so give the code to people you know.
  Playing alone or with bots uses none of this.

IF SOMETHING GOES WRONG
  The log is here:  %APPDATA%\Dead Batteries\logs\godot.log
  Settings and progress are in the same folder, in Dead Batteries.
