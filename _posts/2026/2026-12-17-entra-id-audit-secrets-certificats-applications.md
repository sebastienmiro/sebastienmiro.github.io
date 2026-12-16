---
title: "Auditer les secrets et certificats des applications Entra ID"
date: 2026-12-17 08:00:00 +01:00
layout: post
mermaid: true
categories: [outils, technique]
tags:
  - entra-id
  - workload-identities
  - service-principals
  - microsoft-graph
  - powershell
  - gouvernance
readtime: true
comments: true
sidebar: true
level: Pratique
platform: Microsoft Entra ID
scope:
  - App registrations
  - Service principals
  - Secrets et certificats
cover-img: "assets/img/posts/2026/05/news-entra-cover.png"
thumbnail-img: "assets/img/posts/2026/12/audit-secrets-certificats-thumb.png"
---

Beaucoup d'applications enregistrées dans Entra ID s'authentifient avec un client secret valable un ou deux ans, stocké dans un fichier de configuration. Ces secrets sont rarement inventoriés. On s'en occupe souvent le jour où l'un d'eux expire et où une intégration cesse de fonctionner.

Cet article explique comment faire l'inventaire des secrets et certificats d'un tenant, comment en remplacer une partie par une authentification sans secret, et comment limiter les autres avec des politiques Entra ID. Le script d'audit est en fin d'article.

## Où se trouvent les secrets et les certificats

Ils peuvent être attachés à deux types d'objets. L'audit doit couvrir les deux :

| Objet | Propriétés | Qui les ajoute |
|---|---|---|
| **Application** (app registration) | `passwordCredentials`, `keyCredentials` | Les développeurs et les admins, via le portail ou l'IaC |
| **Service principal** (enterprise app) | `passwordCredentials`, `keyCredentials` | Le portail pour les applications SAML. Un attaquant peut aussi en ajouter |

Un secret ajouté directement sur un **service principal** n'apparaît pas dans la page *App registrations* du portail. Cette technique de persistance a été documentée lors de l'attaque Solorigate. Un attaquant qui a obtenu le rôle *Application Administrator*, ou le contrôle d'une application qui a la permission `Application.ReadWrite.All`, ajoute un secret à un service principal qui a déjà des permissions élevées. Il se connecte ensuite sous l'identité de ce service principal et utilise ses permissions, sans créer de nouvel objet dans le tenant.

```mermaid
flowchart LR
    A[Attaquant avec<br/>Application Administrator] --> B[Ajoute un secret<br/>sur un service principal<br/>existant]
    B --> C[Se connecte avec<br/>le flux client credentials]
    C --> D[Hérite des permissions<br/>applicatives du SP<br/>Mail.Read, Directory.ReadWrite...]

    style B fill:#fee2e2,stroke:#b91c1c
    style D fill:#fee2e2,stroke:#b91c1c
```

Les applications configurées en **SSO SAML** ont normalement un certificat de signature sur leur service principal (un `keyCredential` et le `passwordCredential` associé). Le script les identifie pour éviter les faux positifs.

## Étape 1 : faire l'inventaire

Points à relever :

- **les secrets et certificats expirés**, à supprimer ; ils correspondent souvent à une application qui n'est plus utilisée ;
- **ceux qui expirent bientôt**, pour planifier leur renouvellement ;
- **les durées de vie longues** : au-delà de 12 mois, la rotation est rarement faite ;
- **les secrets sur des service principals non SAML**, à vérifier un par un ;
- **les applications qui ont plusieurs secrets actifs**, souvent après une rotation où l'ancien secret n'a pas été supprimé.

Le script complet est en fin d'article. Il n'a besoin que de droits en lecture (`Application.Read.All`).

## Étape 2 : remplacer les secrets quand c'est possible

Une partie des secrets peut disparaître si l'application change de mode d'authentification :

| Situation | Alternative sans secret |
|---|---|
| Application ou script hébergé dans Azure (Function, App Service, VM, Automation) | **Managed identity** |
| Pipeline CI/CD (GitHub Actions, Azure DevOps, GitLab) | **Fédération d'identité** (`federatedIdentityCredentials`) |
| Application hébergée sur Kubernetes (AKS ou autre) | **Fédération d'identité** |
| Application hébergée chez un autre cloud (AWS, GCP) | **Fédération d'identité** |
| Script ou serveur en local, hors Azure | **Certificat** plutôt que secret, si possible avec une clé non exportable |

Avec la fédération d'identité (*workload identity federation*), l'application accepte un jeton émis par un fournisseur externe, GitHub par exemple, pour un sujet précis (`repo:contoso/infra:environment:prod`). Il n'y a plus de secret à stocker, et l'accès est limité à un dépôt, une branche ou un environnement.

Quand l'application doit garder un identifiant, un **certificat** vaut mieux qu'un secret. Sa clé privée peut être stockée dans un magasin protégé (TPM, HSM, Key Vault) et ne circule pas sur le réseau. Un secret est une simple chaîne de caractères, qu'on retrouve facilement copiée dans un ticket ou un historique de commandes.

## Étape 3 : limiter les secrets restants avec des politiques

Les **app management policies** d'Entra ID permettent d'imposer des règles sur les secrets et les certificats des applications. Il en existe deux types :

- une **politique par défaut au niveau du tenant** (`defaultAppManagementPolicy`), qui s'applique à toutes les applications ;
- des **politiques ciblées** (`appManagementPolicies`), qu'on assigne à certaines applications pour gérer les exceptions.

Les principales restrictions disponibles :

| Restriction | Effet |
|---|---|
| `passwordAddition` | Interdit l'ajout de secrets |
| `passwordLifetime` | Limite la durée de vie des secrets |
| `customPasswordAddition` | Interdit les secrets dont la valeur est fournie par l'utilisateur |
| `symmetricKeyAddition` / `symmetricKeyLifetime` | Interdit les clés symétriques ou limite leur durée de vie |
| `asymmetricKeyLifetime` | Limite la durée de vie des certificats |

Chaque restriction accepte un paramètre `restrictForAppsCreatedAfterDateTime`. La règle ne s'applique alors qu'aux **applications créées après cette date**. Les applications existantes ne sont pas touchées et peuvent être traitées une par une ensuite.

> **Licence** : les app management policies nécessitent une licence **Microsoft Entra Workload ID Premium**. C'est à vérifier avant de prévoir le déploiement.

### Exemple : limiter les secrets à 6 mois pour les nouvelles applications

```powershell
Connect-MgGraph -Scopes "Policy.ReadWrite.ApplicationConfiguration"

$body = @{
    isEnabled = $true
    applicationRestrictions = @{
        passwordCredentials = @(
            @{
                restrictionType = "passwordLifetime"
                maxLifetime = "P180D"
                restrictForAppsCreatedAfterDateTime = "2027-01-01T00:00:00Z"
            },
            @{
                restrictionType = "customPasswordAddition"
                maxLifetime = $null
                restrictForAppsCreatedAfterDateTime = "2027-01-01T00:00:00Z"
            }
        )
    }
}

Invoke-MgGraphRequest -Method PATCH `
    -Uri "https://graph.microsoft.com/v1.0/policies/defaultAppManagementPolicy" `
    -Body ($body | ConvertTo-Json -Depth 5) `
    -ContentType "application/json"
```

### Vérifier la politique en place

```powershell
Invoke-MgGraphRequest -Method GET `
    -Uri "https://graph.microsoft.com/v1.0/policies/defaultAppManagementPolicy" |
    ConvertTo-Json -Depth 6
```

L'ordre de déploiement que je recommande :

1. **Limiter la durée de vie** des secrets et des certificats pour les nouvelles applications. Cette étape gêne rarement les équipes.
2. **Interdire les secrets personnalisés** (`customPasswordAddition`). Il n'y a presque jamais de bonne raison d'en créer.
3. **Interdire les secrets** (`passwordAddition`) pour les nouvelles applications, avec une politique d'exception pour les applications qui en ont besoin.
4. Traiter les applications existantes à partir de l'inventaire.

## Détecter les ajouts de secrets et de certificats

En plus des politiques, il faut surveiller les ajouts. Dans les journaux d'audit Entra ID, deux opérations sont concernées :

- `Update application – Certificates and secrets management` (côté application) ;
- `Add service principal credentials` (côté service principal).

Si les journaux sont envoyés vers Log Analytics ou Microsoft Sentinel :

```kql
AuditLogs
| where TimeGenerated > ago(30d)
| where OperationName == "Add service principal credentials"
    or OperationName has "Certificates and secrets management"
| extend Initiator = coalesce(
    tostring(InitiatedBy.user.userPrincipalName),
    tostring(InitiatedBy.app.displayName))
| extend Target = tostring(TargetResources[0].displayName)
| project TimeGenerated, OperationName, Initiator, Target, Result
| order by TimeGenerated desc
```

Un secret ou un certificat ajouté par un utilisateur sur un **service principal** qui n'est pas une application SAML doit être vérifié.

## Le script d'audit

Le script lit les applications et les service principals du tenant, ignore les service principals qui appartiennent à Microsoft, et produit un fichier CSV avec un statut pour chaque secret et chaque certificat.

```powershell
#Requires -Modules Microsoft.Graph.Applications
<#
.SYNOPSIS
    Inventaire des secrets et certificats des applications et service principals Entra ID.
.PARAMETER ExpiringInDays
    Seuil (en jours) pour signaler un credential proche de l'expiration.
.PARAMETER MaxLifetimeDays
    Durée de vie au-delà de laquelle un credential est signalé comme excessif.
#>
param(
    [int]$ExpiringInDays  = 30,
    [int]$MaxLifetimeDays = 365,
    [string]$OutputPath   = ".\entra-app-credentials-$(Get-Date -Format yyyyMMdd).csv"
)

Connect-MgGraph -Scopes "Application.Read.All" -NoWelcome

$now = Get-Date
$microsoftTenantId = "f8cdef31-a31e-4b4a-93e4-5f571e91255a"
$results = [System.Collections.Generic.List[object]]::new()

function Get-CredentialStatus {
    param($Start, $End)
    $lifetime = ($End - $Start).TotalDays
    $remaining = ($End - $now).TotalDays
    $flags = @()
    if ($remaining -lt 0)                    { $flags += "Expiré" }
    elseif ($remaining -le $ExpiringInDays)  { $flags += "Expire bientôt" }
    if ($lifetime -gt $MaxLifetimeDays)      { $flags += "Durée excessive" }
    if (-not $flags)                         { $flags += "OK" }
    [pscustomobject]@{
        Status        = $flags -join " | "
        LifetimeDays  = [math]::Round($lifetime)
        RemainingDays = [math]::Round($remaining)
    }
}

function Add-Credentials {
    param($Object, [string]$ObjectType, [bool]$IsSaml)
    $activeSecrets = @($Object.PasswordCredentials | Where-Object { $_.EndDateTime -gt $now }).Count

    foreach ($cred in $Object.PasswordCredentials) {
        $s = Get-CredentialStatus -Start $cred.StartDateTime -End $cred.EndDateTime
        $results.Add([pscustomobject]@{
            ObjectType      = $ObjectType
            DisplayName     = $Object.DisplayName
            AppId           = $Object.AppId
            CredentialType  = "Secret"
            CredentialName  = $cred.DisplayName
            KeyId           = $cred.KeyId
            Start           = $cred.StartDateTime
            End             = $cred.EndDateTime
            LifetimeDays    = $s.LifetimeDays
            RemainingDays   = $s.RemainingDays
            Status          = $s.Status
            SamlApp         = $IsSaml
            ActiveSecrets   = $activeSecrets
            ToInvestigate   = ($ObjectType -eq "ServicePrincipal" -and -not $IsSaml)
        })
    }
    foreach ($cred in $Object.KeyCredentials) {
        $s = Get-CredentialStatus -Start $cred.StartDateTime -End $cred.EndDateTime
        $results.Add([pscustomobject]@{
            ObjectType      = $ObjectType
            DisplayName     = $Object.DisplayName
            AppId           = $Object.AppId
            CredentialType  = "Certificat ($($cred.Usage))"
            CredentialName  = $cred.DisplayName
            KeyId           = $cred.KeyId
            Start           = $cred.StartDateTime
            End             = $cred.EndDateTime
            LifetimeDays    = $s.LifetimeDays
            RemainingDays   = $s.RemainingDays
            Status          = $s.Status
            SamlApp         = $IsSaml
            ActiveSecrets   = $activeSecrets
            ToInvestigate   = ($ObjectType -eq "ServicePrincipal" -and -not $IsSaml)
        })
    }
}

Write-Host "Lecture des app registrations..." -ForegroundColor Cyan
Get-MgApplication -All -Property Id,AppId,DisplayName,PasswordCredentials,KeyCredentials |
    ForEach-Object { Add-Credentials -Object $_ -ObjectType "Application" -IsSaml $false }

Write-Host "Lecture des service principals..." -ForegroundColor Cyan
Get-MgServicePrincipal -All -Property Id,AppId,DisplayName,AppOwnerOrganizationId,PreferredSingleSignOnMode,PasswordCredentials,KeyCredentials |
    Where-Object { $_.AppOwnerOrganizationId -ne $microsoftTenantId } |
    Where-Object { $_.PasswordCredentials.Count -gt 0 -or $_.KeyCredentials.Count -gt 0 } |
    ForEach-Object {
        Add-Credentials -Object $_ -ObjectType "ServicePrincipal" -IsSaml ($_.PreferredSingleSignOnMode -eq "saml")
    }

$results | Sort-Object RemainingDays | Export-Csv -Path $OutputPath -NoTypeInformation -Encoding UTF8

# Synthèse
Write-Host "`n=== Synthèse ===" -ForegroundColor Cyan
Write-Host ("Secrets et certificats          : {0}" -f $results.Count)
Write-Host ("Expirés                         : {0}" -f @($results | Where-Object Status -like "*Expiré*").Count)
Write-Host ("Expirent sous $ExpiringInDays jours           : {0}" -f @($results | Where-Object Status -like "*Expire bientôt*").Count)
Write-Host ("Durée > $MaxLifetimeDays jours               : {0}" -f @($results | Where-Object Status -like "*Durée excessive*").Count)
Write-Host ("SP non SAML à vérifier          : {0}" -f @($results | Where-Object ToInvestigate).Count) -ForegroundColor Yellow
Write-Host "`nRapport : $OutputPath"
```

Pour exploiter le résultat, on commence par les lignes `ToInvestigate = True` : chaque secret ou certificat posé sur un service principal non SAML doit avoir un propriétaire et une justification. On traite ensuite ceux qui expirent bientôt, puis ceux dont la durée de vie est trop longue.

## En résumé

- Faire l'inventaire des secrets et des certificats sur les applications **et** sur les service principals.
- Remplacer les secrets par une managed identity ou une fédération d'identité quand c'est possible.
- Limiter les autres avec les app management policies, en commençant par les nouvelles applications.
- Surveiller les ajouts, en priorité sur les service principals.

## Sources

- [Microsoft Entra application management policies - Microsoft Learn](https://learn.microsoft.com/en-us/graph/api/resources/applicationauthenticationmethodpolicy)
- [tenantAppManagementPolicy resource type - Microsoft Graph](https://learn.microsoft.com/en-us/graph/api/resources/tenantappmanagementpolicy)
- [Workload identity federation - Microsoft Learn](https://learn.microsoft.com/en-us/entra/workload-id/workload-identity-federation)
- [Managed identities for Azure resources - Microsoft Learn](https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/overview)
- [Securing workload identities - Microsoft Learn](https://learn.microsoft.com/en-us/entra/workload-id/workload-identities-overview)
- [Microsoft Entra audit log activity reference](https://learn.microsoft.com/en-us/entra/identity/monitoring-health/reference-audit-activities)
