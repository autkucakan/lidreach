# Contributing

LidReach is at the design and feasibility stage. Hardware reports are especially useful because lid behavior differs between machines.

Before implementing a new backend or platform adapter, open an issue describing the problem, the proposed change and how it can be tested. For bug reports, include the OS version, hardware model, power source, lid state, session type, remote access tool and the expected and actual behavior. Remove credentials, access tokens, IP addresses and private device names from logs.

Please keep changes focused. Document any new privileges, services, firewall rules or power-policy modifications and describe how to reverse them. Do not disable hardware safety protections to make a test pass.

Contributions are made under the [MIT License](LICENSE). Run `python -m unittest discover -s tests -v` before submitting a change.
