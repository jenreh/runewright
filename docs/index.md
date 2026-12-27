---
type: home
profiles: []
sources: [app, components, spec, prototype]
layout: home
hero:
  name: "runewright"
  text: "Build ontologies from documents"
  tagline: "Runewright reads your documents and proposes the types and relations for a knowledge graph. Your team and the customer decide what stays."
  actions:
    - theme: brand
      text: Get started
      link: /getting-started
    - theme: alt
      text: View on GitHub
      link: https://github.com/jenreh/runewright
features:
  - icon: "lucide:target"
    title: Goals and state
    details: What Runewright should do, what works today, and what is only planned.
    link: /architecture/01-goals
    linkText: Read the goals
  - icon: "lucide:blocks"
    title: Building blocks
    details: Which folder contains what, and where new code goes.
    link: /architecture/05-building-blocks
    linkText: Find your way
  - icon: "lucide:palette"
    title: Design system
    details: How to build a page with the colors, texts and components of the app.
    link: /development/design-system
    linkText: Build a page
  - icon: "lucide:server"
    title: Operations
    details: Settings, secrets, the container, and the first administrator.
    link: /operations/configuration
    linkText: Configure the app
---

## About
<!-- section: about -->

Runewright is for teams who build a question and answer system from the documents of a customer. An [ontology](architecture/12-glossary.md#ontology) is the list of the kinds of things in these documents and the relations between them.

The product is at an early stage. The web app has only the sign-in, the user administration and the design system. The steps from the documents to the ontology exist as research scripts. The page [Goals](architecture/01-goals.md#what-works-today) has the full list.
