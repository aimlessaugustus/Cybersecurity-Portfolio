# Reporting a Finding

## Breakdown of a Finding

Each finding should contain the same general information that is sculpted to the circumstances of the client. At a minimum, each finding should have the following:

- Description of the finding and the platforms affected by the vulnerability.
- Impact if the finding is left unresolved.
- Affected systems, networks, environments or applications.
- Recommendation for how to address the problem.
- Reference links with additional information about finding and resolving the issue.
- Steps to reproduce the issue and the evidence collected.

Optionally, the following could also be included.

```text
- CVE
- OWASP, MITRE IDs
- CVSS or similar score
- Ease of exploitation and probability of attack
- Any other information that might help learn about and mitigate the attack
```

## Showing the Reproduction Steps Adequately

Don't fall into the trap of assuming that the client has the same level of knowledge and experience as the tester. Consider doing the following:

- Break each step into its own figure. If multiple steps are performed in the same figure, this might confuse a reader unfamiliar with the tooling used.
- If setup is required, capture the full configuration so the reader can see what it should look like before being run (for instance, for a metasploit module). Create a second figure showing the aftermath of the exploit being run.
- After walking through the demonstration, suggest alternative tools that could also be used to validate the findings if you are aware of any.

Ensure that there is no room for debate within an explanation.

## Potential Tool for Report Writing

- Consider WhiteHat
