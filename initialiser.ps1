# Installation de l'observatoire (à lancer une fois, n8n doit tourner).
# Crée les mots de passe (.env), les rôles PostgreSQL, puis démarre Airflow.
$ErrorActionPreference = "Stop"
$racine = $PSScriptRoot
$conteneurPg = "n8n-docker-postgres-1"
$fichierEnv = Join-Path $racine ".env"
$sansBom = New-Object System.Text.UTF8Encoding $false

function New-MotDePasse {
    $octets = New-Object byte[] 24
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($octets)
    return -join ($octets | ForEach-Object { $_.ToString("x2") })
}

function Read-Env {
    $valeurs = @{}
    Get-Content $fichierEnv | Where-Object { $_ -match "^\s*([A-Z_]+)=(.*)$" } |
        ForEach-Object { $valeurs[$Matches[1]] = $Matches[2] }
    return $valeurs
}

if (-not (docker ps --format "{{.Names}}" | Select-String -SimpleMatch $conteneurPg)) {
    throw "Le PostgreSQL de n8n ne tourne pas : lancez d'abord 'docker compose start' dans n8n-docker."
}

if (-not (Test-Path $fichierEnv)) {
    $base = (docker exec $conteneurPg printenv POSTGRES_DB).Trim()
    $contenu = @(
        "# Genere par initialiser.ps1 - ne jamais publier ce fichier",
        "BASE_OFFRES=$base",
        "MDP_AIRFLOW_META=$(New-MotDePasse)",
        "MDP_AIRFLOW_ETL=$(New-MotDePasse)",
        "MDP_POWERBI=$(New-MotDePasse)",
        "MDP_ADMIN_AIRFLOW=$(New-MotDePasse)"
    ) -join "`n"
    [System.IO.File]::WriteAllText($fichierEnv, $contenu + "`n", $sansBom)
    Write-Host ".env cree avec de nouveaux mots de passe."
}
$env_ = Read-Env

Write-Host "Creation des roles et de la base Airflow..."
Get-Content (Join-Path $racine "sql\01_roles.sql") -Raw -Encoding utf8 |
    docker exec -i $conteneurPg sh -c "psql -v ON_ERROR_STOP=1 -q -U `"`$POSTGRES_USER`" -d `"`$POSTGRES_DB`" -v mdp_meta=$($env_.MDP_AIRFLOW_META) -v mdp_etl=$($env_.MDP_AIRFLOW_ETL) -v mdp_powerbi=$($env_.MDP_POWERBI) -v base_offres=$($env_.BASE_OFFRES) -f -"
if ($LASTEXITCODE -ne 0) { throw "Echec de la creation des roles PostgreSQL." }

foreach ($dossier in "logs", "config") {
    New-Item -ItemType Directory -Force (Join-Path $racine $dossier) | Out-Null
}
$motsDePasse = "{`"admin`": `"$($env_.MDP_ADMIN_AIRFLOW)`"}"
[System.IO.File]::WriteAllText((Join-Path $racine "config\mots_de_passe.json"), $motsDePasse, $sansBom)

Write-Host "Demarrage d'Airflow..."
docker compose --project-directory $racine up -d
if ($LASTEXITCODE -ne 0) { throw "Echec du demarrage d'Airflow." }
Write-Host "Airflow : http://localhost:8085 (utilisateur admin, mot de passe MDP_ADMIN_AIRFLOW dans .env)"
