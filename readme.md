## create a backend and frontend folder
# inside backend create venv 
python3 -m venv venv
# activate
source venv/bin/activate
# create a requirement.txt file and install all the library
pip install -r requirements.txt

# for frontend
bun create vite
usheelkumar@Susheels-MacBook-Air frontend % bun create vite
│
◇  Project name:
│  .
│
◇  Select a framework:
│  React
│
◇  Select a variant:
│  JavaScript
│
◇  Which linter to use?
│  Oxlint
│
◆  Install with bun and start now?
│  ● Yes / ○ No
└
now go to vite.config.js
and add server here

now inside the source create a api.js file and write code
