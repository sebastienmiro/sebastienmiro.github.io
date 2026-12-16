---
title: "ITDR Microsoft : présentation de la série"
date: 2026-12-23 08:00:00 +01:00
layout: post
mermaid: true
tags: [series:itdr-microsoft, itdr, entra-id-protection, defender-for-identity, defender-xdr, sentinel]
categories: [analyse, gouvernance]
readtime: true
comments: true
cover-img: "assets/img/banners/banner-itdr.jpg"
thumbnail-img: "assets/img/posts/series/itdr-microsoft/000/000-thumb.jpg"
series: ITDR
series_order: 000
sidebar: true
level: présentation
platform: Microsoft Entra ID
scope:
  - Entra ID
  - Defender XDR
  - Détection et réponse
---

La série *Conditional Access Framework* traitait de la décision d'accès : quelles conditions une authentification doit remplir pour être acceptée. Le [dernier épisode]({% post_url series/conditional-access-framework/2026-04-10-160-caf-trx-limites-structurelles-angles-morts %}) listait les scénarios que l'accès conditionnel ne permet pas d'arrêter : jeton volé par un proxy AiTM, consentement OAuth accordé à une application malveillante, secret ajouté sur un service principal, compte synchronisé compromis dans l'Active Directory local.

Dans ces cas, il faut détecter la compromission puis y répondre. C'est le rôle de l'**ITDR** (*Identity Threat Detection and Response*), c'est-à-dire la détection des attaques qui visent les identités et la réponse à ces attaques. Cette série présente les outils Microsoft qui servent à cela et la façon de les mettre en place.

## Accès conditionnel et ITDR

| | Accès conditionnel | ITDR |
|---|---|---|
| **Objet** | Accepter ou refuser une authentification | Repérer un compte compromis ou utilisé de façon anormale |
| **Moment** | Pendant l'authentification | Avant, pendant et après l'authentification |
| **Données** | Utilisateur, appareil, lieu, application, risque | Journaux et comportements sur la durée |
| **Résultat** | Autoriser, bloquer, exiger un contrôle | Alerter, investiguer, contenir, remédier |

Le lien entre les deux est le **risque calculé par Entra ID Protection** : l'accès conditionnel peut l'utiliser comme condition. Un épisode de la série porte sur ce sujet.

## Les produits concernés

Les fonctions d'ITDR sont réparties entre plusieurs produits Microsoft :

| Produit | Périmètre | Apport | Licence habituelle |
|---|---|---|---|
| **Entra ID Protection** | Connexions et comptes Entra ID | Risque utilisateur et risque de connexion, identifiants divulgués, jetons anormaux | Entra ID P2 |
| **Defender for Identity** | Active Directory local, AD FS, AD CS, Entra Connect | Détection des attaques AD (DCSync, Kerberoasting, pass-the-hash…), état de configuration de l'AD | M365 E5 / E5 Security |
| **Defender for Cloud Apps** | Applications SaaS, applications OAuth | Activité anormale, gouvernance des applications OAuth, contrôle de session | M365 E5 / E5 Security |
| **Defender XDR** | Les produits ci-dessus, plus postes et messagerie | Incidents corrélés, chasse avancée, interruption automatique d'attaque | Inclus avec les produits Defender |
| **Microsoft Sentinel** | Toutes les sources raccordées, y compris hors Microsoft | Rétention longue, règles personnalisées, automatisation | À la consommation |

```mermaid
flowchart LR
    subgraph OnPrem[Active Directory local]
        MDI[Defender for Identity]
    end
    subgraph Cloud[Entra ID et SaaS]
        IDP[Entra ID Protection]
        MDCA[Defender for Cloud Apps]
    end
    subgraph Autres[Autres signaux]
        MDE[Defender for Endpoint]
        MDO[Defender for Office 365]
    end

    MDI --> XDR[Defender XDR<br/>incidents corrélés]
    IDP --> XDR
    MDCA --> XDR
    MDE --> XDR
    MDO --> XDR

    IDP -- risque --> CA[Accès conditionnel]
    XDR --> SEN[Sentinel<br/>rétention, SOAR,<br/>sources tierces]
    XDR -- interruption d'attaque --> R[Désactivation de compte<br/>révocation de session]

    style XDR fill:#dbeafe,stroke:#1d4ed8
    style CA fill:#fef3c7,stroke:#d97706
    style R fill:#fee2e2,stroke:#b91c1c
```

## Les problèmes fréquents sur le terrain

Voici les problèmes que je rencontre le plus souvent, y compris dans des environnements qui ont les bonnes licences :

- **Defender for Identity déployé en partie.** S'il manque un capteur sur un contrôleur de domaine, un serveur AD CS ou un serveur Entra Connect, les attaques qui passent par ce serveur ne sont pas détectées.
- **Risque calculé mais pas utilisé.** Entra ID Protection produit des détections, mais aucune politique d'accès conditionnel ne s'appuie sur le risque et personne ne consulte les rapports.
- **Applications et service principals non surveillés.** Ils sont rarement suivis avec la même attention que les comptes utilisateurs. L'[article sur les secrets et certificats d'applications]({% post_url 2026/2026-12-17-entra-id-audit-secrets-certificats-applications %}) donne une première méthode d'audit.
- **Incidents non traités.** Defender XDR regroupe les alertes en incidents, mais il faut quelqu'un pour les lire rapidement.
- **Réponse non préparée.** La révocation des sessions, la réinitialisation d'un mot de passe en environnement hybride ou la désactivation d'un compte synchronisé doivent être documentées et testées avant un incident.

## Plan de la série

| Épisode | Sujet |
|---|---|
| 000 | Présentation (cet article) |
| 010 | Entra ID Protection : les détections et le calcul du risque |
| 020 | Politiques d'accès conditionnel basées sur le risque |
| 030 | Defender for Identity : Active Directory local et environnements hybrides |
| 040 | Applications OAuth et service principals avec Defender for Cloud Apps |
| 050 | Defender XDR : incidents, corrélation et interruption automatique d'attaque |
| 060 | Requêtes KQL de chasse avancée sur les identités |
| 070 | Sentinel : dans quels cas l'ajouter à Defender XDR |
| 080 | Procédure de réponse pour un compte compromis |
| 090 | Surveiller plusieurs tenants (infogérance) |
| 100 | Ce que les outils Microsoft ne détectent pas |

Le plan pourra être ajusté en cours de série.

## Questions préalables

Avant de lire la suite, trois questions à se poser sur son environnement :

1. **Qui lit les alertes liées aux identités, et dans quel délai ?** Si personne ne les traite, les détections servent peu.
2. **Quelles licences sont actives, et pour quels comptes ?** Si seule une partie des utilisateurs a Entra ID P2, les autres n'ont pas les mêmes détections.
3. **Existe-t-il une procédure écrite et testée pour un compte compromis ?** Elle doit couvrir la révocation des sessions, mais aussi la vérification des règles de boîte aux lettres, des méthodes MFA ajoutées et des consentements OAuth.

Le prochain épisode porte sur Entra ID Protection.

## Sources

- [What is Microsoft Entra ID Protection? - Microsoft Learn](https://learn.microsoft.com/en-us/entra/id-protection/overview-identity-protection)
- [Microsoft Defender for Identity - Microsoft Learn](https://learn.microsoft.com/en-us/defender-for-identity/what-is)
- [Microsoft Defender for Cloud Apps - Microsoft Learn](https://learn.microsoft.com/en-us/defender-cloud-apps/what-is-defender-for-cloud-apps)
- [Automatic attack disruption in Microsoft Defender XDR - Microsoft Learn](https://learn.microsoft.com/en-us/defender-xdr/automatic-attack-disruption)
- [Microsoft Sentinel - Microsoft Learn](https://learn.microsoft.com/en-us/azure/sentinel/overview)
