# ADR 0001 · Plugin de Claude Code con scripts de Python sin dependencias
- Status: proposed · Date: 2026-12-25 · Decider: Dylan

## Context
Cada persona usa Docfiel desde su propio Claude Code. Instalarlo debe bastar para que funcione, y `check` debe correr en CI sin Claude Code.

## Decision
El plugin vive en `plugin/` y el repo es su marketplace. Las skills dirigen el flujo; los scripts usan solo la biblioteca estándar de Python 3.11 o posterior, que incluye `tomllib`. pytest y ruff son dependencias de desarrollo y no se distribuyen.

## Alternatives
- CLI con el Claude Agent SDK: exige API key para distribuirla a otros.
- Solo una skill, sin scripts: el modelo se revisaría a sí mismo.
- Scripts en Node: igual de viable, pero la idea y la experiencia del proyecto están en Python.

## Consequences
Instalación simple y verificación repetible. A cambio, algunos analizadores se escriben a mano, y quien tenga un Python anterior recibe un mensaje claro y debe actualizarlo. Se revierte moviendo los scripts a un paquete con dependencias.
