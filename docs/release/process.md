---
type: release-process
sources: [taskfiles/Taskfile.release.yml, cliff.toml, pyproject.toml, .github/workflows/04_build_and_publish_docker_image.yml]
---

# Release process

There is no release yet. The version number and the release notes come from the commit messages. The [README](https://github.com/jenreh/runewright/blob/main/README.md#commits-and-releases) explains how to write them.

The first release has the version 0.0.1, which is already in the files. For each later release, the command changes the number in `pyproject.toml`, `configuration/config.yaml` and the README.

## Steps
<!-- section: steps -->

1. Merge all changes into `main` and check that the CI passes. Then switch to `main`. You must not have changed files, because the command also commits them.
2. See which version the commits suggest, and read the release notes:

   ```bash
   task release:suggest
   ```

3. Create the release. The command shows the version and asks before it continues:

   ```bash
   task release:build
   ```

   You can also choose the part of the version yourself, e.g., with `task release:build -- minor`. The command then does not ask.

4. The command changes the version, commits and pushes it to `main`, and creates the release on GitHub with the notes. The branch is protected, so only the owner of the repository can do this. See [BRANCHING.md](https://github.com/jenreh/runewright/blob/main/BRANCHING.md#github-rulesets).
5. GitHub then builds the [container image](../operations/deployment.md#get-the-image-of-a-release). Check that the workflow "04 Build and Publish GHCR Image on Release" passes.

Do not write release notes by hand. If a note is wrong, the commit message was wrong.

## Release checklist
<!-- section: checklist -->

- The CI passes for the commit that you release.
- The version number is correct. A breaking change is marked in its commit.
- The documentation describes the released state.
- `SECURITY.md` was read again if the release goes to a server.
- The release exists on GitHub and has notes.
- The container image exists and starts.
