---
title: "Entra ID Protection : les détections et le calcul du risque"
date: 2027-01-06 08:00:00 +01:00
layout: post
mermaid: true
tags: [series:itdr-microsoft, itdr, entra-id-protection, risque-identite, microsoft-graph, kql]
categories: [technique, analyse]
readtime: true
comments: true
cover-img: "assets/img/banners/banner-itdr.jpg"
thumbnail-img: "assets/img/posts/series/itdr-microsoft/010/010-thumb.jpg"
series: ITDR
series_order: 010
sidebar: true
level: Intermédiaire
platform: Microsoft Entra ID
scope:
  - Entra ID Protection
  - Risque utilisateur
  - Risque de connexion
---

Entra ID Protection est disponible dans tous les tenants qui ont des licences Entra ID P2. Dans beaucoup d'environnements, ses rapports ne sont pas consultés, et des utilisateurs restent marqués à risque pendant des mois.

Cet épisode de la série [ITDR Microsoft]({% post_url series/itdr-microsoft/2026-12-23-000-itdr-microsoft-introduction %}) décrit ce que mesure Entra ID Protection, l'origine de ses détections, le calcul et la remédiation du risque, puis l'organisation du suivi. L'utilisation du risque dans l'accès conditionnel fait l'objet de l'épisode suivant.

## Risque de connexion et risque utilisateur

Entra ID Protection calcule deux types de risque :

| | Risque de connexion | Risque utilisateur |
|---|---|---|
| **Question** | Cette connexion est-elle faite par le propriétaire du compte ? | Ce compte est-il compromis ? |
| **Portée** | Une connexion | Le compte |
| **Exemple** | Connexion depuis une IP anonymisée, propriétés inhabituelles | Identifiants retrouvés dans une fuite, activité anormale |
| **Remédiation habituelle** | Prouver son identité (MFA) | Changer le mot de passe, révoquer les sessions |
| **Durée** | Liée à la connexion | Reste jusqu'à la remédiation ou la fermeture |

Chaque risque a trois niveaux : **faible**, **moyen** et **élevé**. Le niveau indique le degré de confiance de Microsoft dans la détection. Il ne mesure pas l'impact possible d'une compromission.

Plusieurs connexions à risque non remédiées font aussi monter le risque de l'utilisateur.

```mermaid
flowchart LR
    D1[Détections<br/>de connexion] --> SR[Risque de<br/>connexion]
    D2[Détections<br/>utilisateur] --> UR[Risque<br/>utilisateur]
    SR -- connexions risquées<br/>non remédiées --> UR
    SR --> R1[MFA réussie<br/>= remédiation]
    UR --> R2[Changement sécurisé<br/>du mot de passe<br/>= remédiation]
    UR --> R3[Action admin :<br/>confirmer compromis,<br/>ignorer, réinitialiser]

    style SR fill:#fef3c7,stroke:#d97706
    style UR fill:#fee2e2,stroke:#b91c1c
```

## Détections en temps réel et hors ligne

Une détection est calculée soit **en temps réel**, pendant l'authentification, soit **hors ligne**, après la connexion, parfois plusieurs heures plus tard.

La différence a une conséquence pour l'accès conditionnel :

- une détection **en temps réel** peut déclencher une politique d'accès conditionnel pendant la connexion ;
- une détection **hors ligne** arrive après la connexion qui l'a provoquée. Elle fait monter le risque utilisateur, et l'accès conditionnel ne pourra agir qu'à la connexion suivante, ou via la réévaluation continue (CAE) pour les applications compatibles.

Une politique fondée uniquement sur le risque de connexion ignore donc les détections hors ligne. Il faut aussi une politique sur le risque utilisateur.

## Les principales détections

La liste complète change régulièrement et se trouve dans la documentation Microsoft. Voici celles que je rencontre le plus souvent, regroupées par type de menace.

### Accès depuis une infrastructure suspecte

| Détection | Type | Ce qu'elle signale |
|---|---|---|
| Anonymous IP address | Connexion, temps réel | Tor, VPN anonymisants |
| Malicious IP address | Connexion, hors ligne | IP associée à des échecs massifs ou à une activité malveillante |
| Verified threat actor IP | Connexion, temps réel | IP liée à un acteur suivi par Microsoft Threat Intelligence |
| Microsoft Entra threat intelligence | Connexion ou utilisateur | Activité correspondant à un schéma d'attaque connu |

### Comportement inhabituel

| Détection | Type | Ce qu'elle signale |
|---|---|---|
| Unfamiliar sign-in properties | Connexion, temps réel | Lieu, appareil, ASN jamais vus pour cet utilisateur |
| Atypical travel | Connexion, hors ligne | Deux connexions géographiquement incompatibles |
| Password spray | Connexion | Le compte fait partie d'une attaque par pulvérisation de mots de passe |
| Anomalous user activity | Utilisateur, hors ligne | Changements d'annuaire inhabituels (rôles, méthodes d'authentification…) |

### Vol de jetons et contournement de la MFA

| Détection | Type | Ce qu'elle signale |
|---|---|---|
| Anomalous token | Connexion | Caractéristiques de jeton inhabituelles (durée, provenance), possible rejeu |
| Token issuer anomaly | Connexion, hors ligne | Émetteur SAML compromis (scénario de type Golden SAML) |
| Attacker in the Middle | Connexion, hors ligne | Session interceptée par un proxy AiTM |
| Possible attempt to access Primary Refresh Token | Utilisateur | Tentative de vol de PRT détectée sur le poste par Defender for Endpoint |

### Compromission avérée

| Détection | Type | Ce qu'elle signale |
|---|---|---|
| Leaked credentials | Utilisateur, hors ligne | Couple identifiant / mot de passe valide retrouvé dans une fuite |
| User reported suspicious activity | Utilisateur | L'utilisateur a refusé une demande MFA et l'a signalée comme frauduleuse |

Deux remarques :

- **Leaked credentials** suppose la **synchronisation des hachages de mots de passe** pour les comptes hybrides. Sans PHS, Microsoft ne peut pas comparer les identifiants retrouvés avec ceux de l'annuaire.
- Plusieurs détections proviennent d'**autres produits** (Defender for Cloud Apps, Defender for Endpoint, Defender XDR). Elles n'apparaissent que si ces produits sont déployés.

## Fonctionnalités selon la licence

| Fonctionnalité | Free / P1 | P2 |
|---|---|---|
| Rapports d'utilisateurs et de connexions à risque | Partiels, sans le détail des détections | Complets |
| Détail de chaque détection | Limité | Oui |
| Accès conditionnel basé sur le risque | Non | Oui |
| Export et API complètes | Limités | Oui |
| Risque des identités de charge de travail | Non | Workload ID Premium |

Avec des licences P1, on voit qu'il y a des utilisateurs à risque, sans pouvoir utiliser ce risque dans l'accès conditionnel. Si seule une partie des utilisateurs a P2, les autres comptes ne sont pas surveillés de la même façon.

## Remédiation

Un risque reste ouvert tant qu'il n'est pas remédié ou fermé par un administrateur :

| Action | Par qui | Effet |
|---|---|---|
| MFA réussie sur une connexion à risque | Utilisateur | Le risque de connexion est remédié |
| Changement sécurisé du mot de passe (après MFA) | Utilisateur | Le risque utilisateur est remédié |
| Réinitialisation du mot de passe | Admin | Le risque utilisateur est remédié |
| **Confirm compromised** | Admin | Le risque passe à élevé. Microsoft utilise ce retour pour améliorer ses détections |
| **Confirm safe** / **Dismiss risk** | Admin | Ferme le risque sans action sur le compte |

Trois points à vérifier :

- **Environnements hybrides.** Un changement de mot de passe fait dans l'AD local ne ferme le risque utilisateur que si l'option *Allow on-premises password change to reset user risk* est activée dans les paramètres d'Entra ID Protection, avec PHS en place. Sinon, l'utilisateur reste à risque après avoir changé son mot de passe.
- **Utilisateurs sans mot de passe.** Un utilisateur qui se connecte uniquement par passkey ou Windows Hello ne peut pas fermer son risque en changeant de mot de passe. Microsoft a ajouté des options de remédiation pour ces comptes. Il faut lire la documentation à jour avant d'écrire les politiques.
- **Fermetures en masse.** Il arrive qu'on ignore tous les risques d'un coup pour vider le rapport. On perd alors la trace des comptes qui étaient compromis. Chaque fermeture doit être justifiée.

## Extraire les données

### Lister les utilisateurs à risque avec Microsoft Graph

```powershell
Connect-MgGraph -Scopes "IdentityRiskyUser.Read.All", "IdentityRiskEvent.Read.All" -NoWelcome

# Utilisateurs actuellement à risque
$riskyUsers = Get-MgRiskyUser -All -Filter "riskState eq 'atRisk'" |
    Select-Object UserPrincipalName, RiskLevel, RiskState, RiskLastUpdatedDateTime

$riskyUsers | Sort-Object RiskLevel, RiskLastUpdatedDateTime | Format-Table -AutoSize

# Utilisateurs dont le risque n'a pas évolué depuis plus de 30 jours
$riskyUsers | Where-Object { $_.RiskLastUpdatedDateTime -lt (Get-Date).AddDays(-30) } |
    Measure-Object | Select-Object @{n='À risque depuis plus de 30 jours'; e={$_.Count}}
```

### Détections des 30 derniers jours par type

```powershell
$since = (Get-Date).AddDays(-30).ToString("yyyy-MM-ddTHH:mm:ssZ")

Get-MgRiskDetection -All -Filter "detectedDateTime ge $since" |
    Group-Object RiskEventType |
    Sort-Object Count -Descending |
    Select-Object Count, Name |
    Format-Table -AutoSize
```

Ce regroupement montre par où commencer. Un grand nombre de détections *unfamiliarFeatures* vient souvent d'utilisateurs en déplacement ou d'un VPN, et diminue quand on déclare des lieux nommés. Les détections *leakedCredentials* sont à traiter en priorité.

### Côté Log Analytics ou Sentinel

Si les journaux de connexion sont exportés, la table `SigninLogs` permet de comparer le niveau de risque et le résultat des connexions :

```kql
SigninLogs
| where TimeGenerated > ago(30d)
| where RiskLevelDuringSignIn in ("medium", "high")
| summarize
    Connexions = count(),
    Reussies = countif(ResultType == 0),
    Remediees = countif(RiskState == "remediated"),
    Utilisateurs = dcount(UserPrincipalName)
    by RiskLevelDuringSignIn, bin(TimeGenerated, 1d)
| order by TimeGenerated desc
```

Les connexions à risque moyen ou élevé qui ont réussi sans remédiation sont à examiner : aucune politique n'est intervenue pendant ces connexions.

## Mettre en place le suivi

Tant qu'il n'y a pas de politique automatique (voir l'épisode suivant), il faut une revue manuelle. Par exemple :

1. **Chaque jour** : traiter les risques **élevés**, utilisateurs et connexions. Ce sont les détections les plus fiables.
2. **Chaque semaine** : passer en revue les risques **moyens**, en commençant par les détections de vol de jeton, AiTM et identifiants divulgués.
3. **Chaque mois** : analyser la répartition des détections par type et ajuster la configuration (lieux nommés, exclusions VPN, paramètres hybrides) pour réduire les faux positifs.
4. **En continu** : s'assurer qu'aucun utilisateur ne reste à risque au-delà d'un délai défini.

Le risque **faible** génère beaucoup de faux positifs. Il est surtout utile comme information complémentaire pendant une investigation.

## En résumé

- Le **risque de connexion** concerne une authentification ; le **risque utilisateur** concerne le compte.
- Le niveau de risque indique le degré de confiance de la détection.
- Les détections **hors ligne** arrivent après la connexion et ne peuvent être prises en compte que via le risque utilisateur.
- Plusieurs détections dépendent d'**autres produits** Defender et de la **synchronisation des hachages**.
- Chaque risque doit être remédié, ou fermé avec une justification.

Le prochain épisode porte sur les politiques d'accès conditionnel basées sur le risque.

## Sources

- [What is Microsoft Entra ID Protection? - Microsoft Learn](https://learn.microsoft.com/en-us/entra/id-protection/overview-identity-protection)
- [What are risk detections? - Microsoft Learn](https://learn.microsoft.com/en-us/entra/id-protection/concept-identity-protection-risks)
- [Remediate risks and unblock users - Microsoft Learn](https://learn.microsoft.com/en-us/entra/id-protection/howto-identity-protection-remediate-unblock)
- [Investigate risk - Microsoft Learn](https://learn.microsoft.com/en-us/entra/id-protection/howto-identity-protection-investigate-risk)
- [riskyUser resource type - Microsoft Graph](https://learn.microsoft.com/en-us/graph/api/resources/riskyuser)
- [riskDetection resource type - Microsoft Graph](https://learn.microsoft.com/en-us/graph/api/resources/riskdetection)
