# Changelog

What changed in each release. The newest section's lines appear in the app as "What's new" when an
update is offered, so write them for the owner, not for programmers. Each release needs a section
here before the release script will run.

## [0.2.0] - unreleased
- The app now comes as a ready-to-use program: a Mac app (Apple chip) and a Windows program, with no
  Python needed.
- Check for updates now works in those programs. It looks at the published releases, downloads the
  new version, checks it, and replaces itself. Your data is never touched, and the old version is kept
  as a backup (and put back if the new one doesn't work).
- The app checks by itself once a day when it opens, and only speaks up when there is something new.
