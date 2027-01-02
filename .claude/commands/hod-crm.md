---
description: HOD CRM: open, change or ask about the High On Dance lead, student, fees and batch tracker
argument-hint: [what you want, e.g. open it, add a field, change a message]
---
Help with the High On Dance CRM: $ARGUMENTS

Read `hod-crm/README.md` first. The live CRM is the user's own Claude artifact titled "HOD CRM"; find it with the artifacts tools (`list_artifacts`, query "HOD CRM"). `hod-crm/` in this repo is a copy of its code.

- **No request, or "open":** give the artifact's link and say in one line what you can do.
- **Changing it:** read the live version first, because it may be newer than the copy. Edit the live artifact with `edit_version`, keeping its database and saved data as they are. Then update `hod-crm/` to match and commit.
- **Questions about leads, students or fees:** read the artifact's database. Change or delete records only when the user asks for that exact change.
- **Privacy:** this repo is public. Never commit customer names, phone numbers, payments or exports.
