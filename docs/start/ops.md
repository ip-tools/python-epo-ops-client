(ops-credentials)=

# OPS credentials

:::{div} sd-text-muted
Register an EPO Developer Portal account and obtain OPS consumer credentials.
:::

The EPO OPS API requires an OPS account. The [EPO Developer Portal][developer
portal] issues the consumer key and secret that `epo_ops.Client` uses for
authentication.

## Account registration

1. Apply for account registration at the [EPO Developer Portal][developer
   portal] and submit the form. Choose the "Non-paying" access method unless
   you need the "Paying" method.
2. Wait for the email confirmation from the EPO Developer Portal.
3. Log in to the EPO Developer Portal.
4. Select **My Apps** in the upper right corner.
5. Click **Add a new App** and enter an application name, such as
   `python-epo-ops-client`.
6. Copy the **Consumer Key** and **Consumer Secret** that the portal shows.
   Pass them to `epo_ops.Client(key=..., secret=...)`.

The "Non-paying" access method includes a weekly traffic volume of 3.5 GB,
which is usually sufficient for one person's research work. The "Paying"
access method offers unlimited traffic volume for a fee. See the current EPO
price list for details.

Users must respect the fair use charter for the EPO's online patent
information products, and OPS enforces its own throttling and quota limits.

## Related resources

- [EPO Developer Portal][developer portal]
- [Open Patent Services][ops]
- [OPS version 3.2 reference guide][ops guide]
- [PatZilla's EPO Open Patent Services guide][patzilla ops], the source of this
  walkthrough

[developer portal]: https://developers.epo.org/home-page
[ops guide]: https://link.epo.org/web/ops_v3.2_documentation_-_version_1.3.19_en.pdf
[ops]: https://www.epo.org/searching-for-patents/data/web-services/ops.html
[patzilla ops]: https://patzilla.readthedocs.io/connect/ops/index.html#account-registration
