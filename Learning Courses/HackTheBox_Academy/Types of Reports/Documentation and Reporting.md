# Documentation and Reporting

I am using this space to take notes from HTB's documentation and reporting module, so that I can make regular notes as I progress through courses, and do it more efficiently.

## Different Types of Assessment

- Internal assessments are conducted behind a firewall.
  
- External assessments are conducted from behind the firewall.

- Vulnerability assessments involve running an automated scan of a target of evaluation to enumerate vulnerabilities. No exploitation is attempted. Client is fed issues and false positives.

- Penetration testing can be black box, white box or grey box depending on how much information is given. Testing can be performed with zero evasion (aiming to find as many vulnerabilities as possible), hybrid evasion, or evasive testing (When you try to remain undetected as long as possible during testing).

- Purple team assessments are a combined effort between red teams and blue teams to review a toolset and response to a given threat.

- Cloud testing can benefit from people with knowledge of cloud architecture and administration.
  
- IoT testing has three major components: network, cloud and application. Folks who specialize in these three areas individually will assist during different parts of testing.
  
- Web application pen testing may aim to test both the application itself and the infrastructure, with the initial compromise being the web application itself.

- Hardware penetration testing is conducted on IoT type devices, but can extend to the physical security of devices like laptops and kiosks.

## Components of a Report

### Prioritising Efforts

It's important to filter out noise and focus efforts to prioritise findings during a test. It's importation to understand the output that tools produce. It is worthwhile to report informal findings, but rather than spending time reporting minor non-exploitable issues, you can report being aware of them, but unable to exploit them in a meaningful way.

### Writing an Attack Chain

The attack chain is the way to show the course of action that was taken during testing. This can also help readers connect the dots between individual findings, such as how multiple medium-risk vulnerabilities can be chained to produce a high-risk one.

An example of an attack chain is shown below:

```markdown
1. The tester utilized the `Responder` tool to obtain an NTLMv2 password hash for a domain user, `bsmith`.
2. This password hash was successfully cracked offline using the `Hashcat` tool to reveal the user's cleartext password, which granted a foothold into the `INLANEFREIGHT.LOCAL` domain, but with no more privileges than a standard domain user.
3. The tester then ran the `BloodHound.py` tool, a Python version of the popular `SharpHound` collection tool to enumerate the domain and create visual representations of attack paths. Upon review, the tester found that multiple privileged users existed in the domain configured with Service Principal Names (SPNs), which can be leveraged to perform a Kerberoasting attack and retrieve TGS Kerberos tickets for the accounts which can be cracked offline using `Hashcat` if a weak password is set. From here, the tester used the `GetUserSPNs.py` tool to carry out a targeted Kerberoasting attack against the `mssqlsvc` account, having found that the `mssqlsvc` account had local administrator rights over the host `SQL01.INLANEFREIGHT.LOCAL` which was an interesting target in the domain.
4. The tester successfully cracked this account's password offline, revealing the cleartext value.
5. The tester authenticated to the host `SQL01.INLANEFREIGHT.LOCAL` and retrieved a cleartext password from the host's registry by decrypting LSA secrets for an account (`srvadmin`), which was set up for autologon.
6. This `srvadmin` account had local administrator rights over all servers (aside from Domain Controllers) in the domain, so the tester logged into the `MS01.INLANEFREIGHT.LOCAL` host and retrieved a Kerberos TGT ticket for a logged-in user, `pramirez`. This user was part of the `Tier I Server Admins` group, which granted the account DCSync rights over the domain object. This attack can be utilized to retrieve the NTLM password hash for any user in the domain, resulting in domain compromise and persistence via a Golden Ticket.
7. The tester used the `Rubeus` tool to extract the Kerberos TGT ticket for the `pramirez` user and perform a Pass-the-Ticket attack to authenticate as this user.
8. Finally, the tester performed a DCSync attack after successfully authenticating with this user account via the `Mimikatz` tool, which ended in domain compromise.
```

## Writing a Strong Executive Summary

The executive summary is a high-level summary of a report aimed at non-technical decision makers. To maximise the effectiveness of the Executive Summary, the following should be considered.

- It should be written for someone with no technical experience.
- Assume that the reader does not practice cyber security daily.
- This may be the first time they've encountered a penetration test.
- Assume that the attention span of the reader is small. If lost, it cannot be won back.
- A reader shouldn't have to google to understand context.

### Do

- Be as specific as possible regarding metrics.
- Keep it as a summary. If it is more than 2 pages, it is too verbose.
- Describe the types of things you managed to access.
- Describe general things that need to improve to mitigate discovered risks.
- If you have experience, provide a general expectation on how much effort will be needed to fix.

### Do Not

- Name specific vendors.
- Use acronyms.
- Spend more time talking about other items than the significant findings of the report.
- Use unknown vocabulary.
- Reference a more technical section of the report.

## Summary of Recommendations

Lists the short, medium and long term recommendations based on findings and the current state of the target environment. Be prepared to prioritise remediation if needed. Each recommendation should be tied back to a specific finding.

## Findings

This section shows the technical evidence to validate and reproduce issues.

## Static Appendices

Should be common across all reports.

- Scope
- Methodology
- Severity Ratings
- Biographies

## Dynamic Appendicies

May be included depending on the types of report.

- Exploitation attempts and payloads.
- Compromised credentials.
- Configuration changes.
- Additional affected scope.
- Information gathering.
- Domain password analysis.
