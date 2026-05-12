Script used to generate alarm server configuration.

Human should modify PVsTable.xlsx:
- For now, only PVs from PLC ioc are integrated.
- There are different tabs for diferent subsystems - these can correspont to diferent
    IOCs in the future. Question is should LE, C, HE and SM be one IOC or not, but
    SS and SD should be separate IOCs
- if a PV name is A:B:C:D then put it in tab A, row with first cell B, second cell C
    and put D in the corresponding place (wherever you put is fine for the script but
    consider right placement for human visibility)

Script will generate 2 files:
- PVsRaw.xlsx: This table can be more convenient for a human to read in some cases.
- alarm server xml: This should be copied to nalms repo to libi_config folder and
    have the same name as mentioned in docker-compose line 85. Than a simple docker
    compose down; docker compose up command sequence should modify the alarm server.


To add more alarms to alarm server, you need to specify in
generate_alarms function or function call. on line 63, you
can see the default where only all Pressure:Get PVs are
added to alarm server (rules as to when to trigger are set
in the IOC with HIGH, HIHI, LOW, LOLO). You should add more
pairs by either changing the default in line 63 or changing
the function call in line 132.
Please note that suffixes_over_all variable defines that
ever single PV with these suffixes will be added to alarm
server. Maybe more should be added, e.g. Interlock and
other *:OK?

Please note that the nalms_libi repo is almost the same
like the original. There are only some diferences that can
be seen in the libi_config folder, and docker_compose is
modified accordingly
