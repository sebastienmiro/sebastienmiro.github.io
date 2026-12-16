---
title: "Protéger l'enregistrement des méthodes MFA avec l'accès conditionnel et le Temporary Access Pass"
date: 2026-12-30 08:00:00 +01:00
layout: post
mermaid: true
tags: [series:un-risque-une-mesure, entra-id, mfa, conditional-access, temporary-access-pass, authentication-methods]
categories: [technique, gouvernance]
readtime: true
comments: true
cover-img: "assets/img/banners/banner4.jpg"
thumbnail-img: "assets/img/posts/series/un-risque-une-mesure/2026-12-30-enregistrement-mfa-attaquant-temporary-access-pass.png"
series: R1M
series_order: 110
sidebar: true
level: Pratique
platform: Microsoft Entra ID
scope:
  - Entra ID
  - Conditional Access
  - Temporary Access Pass
  - Méthodes d'authentification
---

Dans Entra ID, un utilisateur enregistre lui-même ses méthodes MFA sur la page *Informations de sécurité*. Par défaut, cette page est accessible depuis n'importe quel réseau et n'importe quel appareil. Si le compte n'a encore aucune méthode MFA, le mot de passe suffit pour en ajouter une.

Cet épisode décrit le risque qui en découle et la mesure correspondante : une politique d'accès conditionnel sur l'enregistrement des informations de sécurité, avec le Temporary Access Pass (TAP) pour les nouveaux utilisateurs.

## Le risque

Deux situations sont concernées.

**Compte sans méthode MFA.** C'est le cas d'un compte qui vient d'être créé, d'un compte de service converti en compte utilisateur, ou d'un utilisateur qui n'a jamais terminé son enregistrement. Si un attaquant obtient le mot de passe (fuite, password spray, mot de passe initial envoyé par e-mail), il se connecte et Entra ID lui propose d'enregistrer une méthode MFA. Il enregistre la sienne. Le compte est alors protégé par une MFA que l'attaquant contrôle, et il passe toutes les politiques qui exigent la MFA.

**Compte avec MFA, session volée.** Après un phishing de type AiTM (voir l'[épisode 2]({% post_url series/un-risque-une-mesure/2025-12-16-mfa-pas-suffisant-phishing %})), l'attaquant dispose d'une session valide. Une de ses premières actions est souvent d'ajouter sa propre méthode MFA au compte. Il garde ainsi un accès même après l'expiration de la session volée ou un changement de mot de passe.

```mermaid
flowchart TD
    A[Attaquant avec<br/>le mot de passe] --> B{Le compte a déjà<br/>une méthode MFA ?}
    B -->|Non| C[Entra ID propose<br/>d'enregistrer une méthode]
    C --> D[L'attaquant enregistre<br/>sa propre méthode]
    B -->|Oui| E[Phishing AiTM :<br/>vol de la session]
    E --> F[Ajout d'une méthode<br/>depuis la session volée]
    D --> G[Accès durable au compte]
    F --> G

    style D fill:#fee2e2,stroke:#b91c1c
    style F fill:#fee2e2,stroke:#b91c1c
    style G fill:#fee2e2,stroke:#b91c1c
```

Pour savoir combien de comptes sont dans la première situation :

```powershell
Connect-MgGraph -Scopes "AuditLog.Read.All" -NoWelcome

Get-MgReportAuthenticationMethodUserRegistrationDetail -All -Filter "isMfaRegistered eq false" |
    Where-Object { $_.UserType -eq "member" } |
    Select-Object UserPrincipalName, IsAdmin, LastUpdatedDateTime |
    Sort-Object UserPrincipalName
```

Ce rapport nécessite une licence Entra ID P1 ou P2.

## La mesure

L'accès conditionnel permet de cibler une action utilisateur à la place d'une application. L'action *Register security information* correspond à l'enregistrement et à la modification des méthodes d'authentification.

La politique à créer :

| Paramètre | Valeur |
|---|---|
| Utilisateurs | Tous les utilisateurs, sauf les comptes brise-glace |
| Ressource cible | Action utilisateur : *Register security information* |
| Contrôle d'accès | Exiger une authentification multifacteur |

Avec cette politique, il faut avoir passé une MFA pour enregistrer une méthode. Un attaquant qui n'a que le mot de passe est bloqué.

Un nouvel utilisateur n'a pas encore de méthode et serait bloqué lui aussi. Le **Temporary Access Pass** règle ce cas. C'est un code à durée limitée, remis par un administrateur ou par le support, qui compte comme une authentification forte. L'utilisateur se connecte avec son TAP, ce qui remplit la condition de la politique, puis enregistre ses méthodes définitives.

```mermaid
flowchart LR
    A[Création du compte] --> B[Le support génère un TAP<br/>après vérification d'identité]
    B --> C[L'utilisateur se connecte<br/>avec le TAP]
    C --> D[Il enregistre sa passkey<br/>ou Microsoft Authenticator]
    D --> E[Le TAP expire]

    style B fill:#dbeafe,stroke:#1d4ed8
    style D fill:#d1fae5,stroke:#047857
```

### Activer le Temporary Access Pass

Le TAP s'active dans **Entra ID > Méthodes d'authentification > Stratégies**. Les paramètres à définir :

| Paramètre | Recommandation |
|---|---|
| Cible | Tous les utilisateurs, ou un groupe pour commencer |
| Durée de vie par défaut | 1 heure |
| Durée de vie maximale | 8 heures, davantage seulement si l'accueil des nouveaux arrivants l'exige |
| Usage unique | Oui par défaut |

Un TAP ne peut être créé que par un *Authentication Administrator*, un *Privileged Authentication Administrator* ou un rôle supérieur. Pour un compte qui a lui-même un rôle d'administration, il faut le rôle *Privileged Authentication Administrator*.

### Créer un TAP pour un utilisateur

```powershell
Connect-MgGraph -Scopes "UserAuthenticationMethod.ReadWrite.All" -NoWelcome

$tap = New-MgUserAuthenticationTemporaryAccessPassMethod `
    -UserId "prenom.nom@contoso.com" `
    -BodyParameter @{
        lifetimeInMinutes = 60
        isUsableOnce      = $true
    }

$tap.TemporaryAccessPass
```

Le code n'est affiché qu'à la création. Il doit être transmis par un canal différent de la messagerie du compte concerné, après vérification de l'identité de l'utilisateur.

### Créer la politique d'accès conditionnel

La politique est créée en mode rapport seul. On l'active après avoir observé les journaux de connexion pendant quelques jours.

```powershell
Connect-MgGraph -Scopes "Policy.ReadWrite.ConditionalAccess", "Policy.Read.All" -NoWelcome

$breakGlassGroupId = "00000000-0000-0000-0000-000000000000"  # groupe des comptes brise-glace

$policy = @{
    displayName = "CA - Enregistrement des informations de sécurité - MFA exigée"
    state       = "enabledForReportingButNotEnforced"
    conditions  = @{
        users = @{
            includeUsers  = @("All")
            excludeGroups = @($breakGlassGroupId)
        }
        applications = @{
            includeUserActions = @("urn:user:registersecurityinfo")
        }
    }
    grantControls = @{
        operator        = "OR"
        builtInControls = @("mfa")
    }
}

New-MgIdentityConditionalAccessPolicy -BodyParameter $policy
```

## Ordre de déploiement

1. Activer le TAP dans la stratégie des méthodes d'authentification.
2. Écrire la procédure du support : comment vérifier l'identité d'un utilisateur avant de lui remettre un TAP, et par quel canal.
3. Traiter les comptes sans méthode MFA listés plus haut : enregistrement avec un TAP, ou désactivation des comptes qui ne servent plus.
4. Créer la politique en mode rapport seul et vérifier les résultats dans les journaux de connexion.
5. Activer la politique.

L'étape 2 est nécessaire : si le support remet un TAP sur simple appel téléphonique, un attaquant peut l'obtenir par ingénierie sociale.

## Surveiller les ajouts de méthodes

La politique ne couvre pas le cas de la session volée, puisque cette session contient déjà une MFA valide. Il faut donc aussi surveiller les changements de méthodes d'authentification dans les journaux d'audit.

```kql
AuditLogs
| where TimeGenerated > ago(30d)
| where OperationName in (
    "User registered security info",
    "User deleted security info",
    "Admin registered security info")
| extend Utilisateur = tostring(TargetResources[0].userPrincipalName)
| extend Auteur = coalesce(
    tostring(InitiatedBy.user.userPrincipalName),
    tostring(InitiatedBy.app.displayName))
| extend AdresseIP = tostring(InitiatedBy.user.ipAddress)
| project TimeGenerated, OperationName, Utilisateur, Auteur, AdresseIP, ResultDescription
| order by TimeGenerated desc
```

Les événements à vérifier en priorité :

- une méthode ajoutée peu de temps après une connexion à risque ;
- une méthode ajoutée depuis une adresse IP ou un pays inhabituel pour l'utilisateur ;
- une méthode ajoutée puis l'ancienne supprimée dans la même session ;
- tout ajout de méthode sur un compte d'administration.

## Limites

- **Session volée.** La politique ne bloque pas un attaquant qui a déjà une session avec MFA. Pour ce cas, il faut une MFA résistante au phishing, la protection des jetons et la surveillance décrite ci-dessus.
- **Invités.** Si les paramètres d'accès inter-tenants font confiance à la MFA du tenant d'origine, les invités enregistrent leurs méthodes chez eux. Sinon, la politique s'applique aussi à eux et il faut prévoir leur cas.
- **Comptes brise-glace.** Ils doivent être exclus, comme pour toutes les politiques d'accès conditionnel, et leurs méthodes enregistrées à l'avance.
- **Processus de support.** Le TAP ne protège que si l'identité de l'utilisateur est vérifiée avant de le lui remettre.

## En résumé

- Par défaut, un mot de passe suffit pour enregistrer une méthode MFA sur un compte qui n'en a pas.
- Une politique d'accès conditionnel sur l'action *Register security information* exige une MFA avant tout enregistrement.
- Le Temporary Access Pass permet aux nouveaux utilisateurs de s'enregistrer malgré cette politique.
- Les ajouts de méthodes d'authentification doivent être surveillés dans les journaux d'audit.

## Sources

- [Conditional Access: securing security info registration - Microsoft Learn](https://learn.microsoft.com/en-us/entra/identity/conditional-access/policy-all-users-security-info-registration)
- [Configure Temporary Access Pass - Microsoft Learn](https://learn.microsoft.com/en-us/entra/identity/authentication/howto-authentication-temporary-access-pass)
- [Conditional Access: user actions - Microsoft Learn](https://learn.microsoft.com/en-us/entra/identity/conditional-access/concept-conditional-access-cloud-apps)
- [Authentication methods activity - Microsoft Learn](https://learn.microsoft.com/en-us/entra/identity/authentication/howto-authentication-methods-activity)
