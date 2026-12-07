BONJOUR ATTENDANCE SYNC
=======================
This small program runs on ONE office computer that stays switched on and is connected to the same
network as the attendance machine. Every 10 minutes it copies new punches to the online HR app.

SETUP (about 10 minutes)
1. Copy this whole folder to the computer, for example to C:\BonjourSync
2. Install Python from python.org. Tick "Add Python to PATH" and "Install for all users".
3. Right-click install.bat and choose "Run as administrator".
4. When Notepad opens, set:
     - ip         : the machine's IP address (Machine menu > Comm > Ethernet)
     - supabase_key : your Supabase SECRET key (keep this file private)
   Save and close Notepad.
5. The test must print "OK". Then press a key to schedule the automatic sync.

CHECK THAT IT WORKS
- Ask someone to punch, wait 10 minutes, then open the app > Dashboard.
  "Last punch received" shows the newest punch.
- Open sync.log in this folder to see every run.

TROUBLESHOOTING
- "cannot reach the machine": check the IP, and that this computer and the machine are on the same
  network. In Command Prompt run:  ping <machine IP>
- Port: ZKTeco machines use 4370. If you set a Comm Key on the machine, put it in "password".
- "HTTP 401/403": the Supabase key is wrong, or HR_SQL.txt has not been run.
- Several machines: add more lines inside "devices" in config.json.
- The machine keeps its own copy of punches, so nothing is lost if the computer is off.
  Missing data is sent the next time the sync runs.
