# NginxDeploy-ACR-AppService

### Static Website Containerised with Nginx, Deployed via Azure DevOps CI/CD to Azure App Service

![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker&logoColor=white)
![Azure](https://img.shields.io/badge/Azure-0078D4?style=flat&logo=microsoft-azure&logoColor=white)
![Azure DevOps](https://img.shields.io/badge/Azure%20DevOps-0078D7?style=flat&logo=azuredevops&logoColor=white)
![Nginx](https://img.shields.io/badge/Nginx-009639?style=flat&logo=nginx&logoColor=white)
![Azure App Service](https://img.shields.io/badge/Azure%20App%20Service-Linux%20Containers-0078D4?style=flat&logo=microsoftazure&logoColor=white)
![Azure AD](https://img.shields.io/badge/Azure%20AD-Entra%20ID-0078D4?style=flat&logo=microsoftazure&logoColor=white)

## 📌 Overview

This project demonstrates a complete **Azure cloud deployment and DevOps security workflow** — from containerising a static HTML/CSS/JS website with **Nginx**, through an automated **Azure DevOps CI/CD pipeline**, into **Azure Container Registry (ACR)**, and finally deployed live to **Azure App Service (Web App for Containers)**.

The focus of this project is not just building and running a container, but properly configuring the **identity, security, and access control** needed to connect Azure DevOps to Azure resources in a production-appropriate way — using **Azure AD (Entra ID) app registration**, **client secrets**, and **RBAC role assignments**, rather than relying on broad or default permissions.

## ✅ What's Demonstrated (End-to-End, Verified in Azure)

### 1. Containerising the Application
- Static website (HTML, CSS, JS, image assets) served using **Nginx**
- `Dockerfile`:
  ```dockerfile
  FROM nginx
  COPY . /usr/share/nginx/html
  ```
- Source code hosted and version-controlled in an **Azure Repos** Git repository

### 2. Secure Identity & Access Configuration (Azure AD / Entra ID)
- Registered an application (`dockhtml`) in **Azure Active Directory (Entra ID)** to represent the CI/CD pipeline's identity
- Generated a **client secret** under Certificates & Secrets for secure, non-interactive authentication
- Assigned the **Contributor** role to the application via **Access Control (IAM)**, scoping permissions appropriately rather than granting Owner-level access
- Selected the registered application as a **member** in the role assignment to complete the trust relationship

### 3. Azure DevOps Service Connection
- Created a **Docker Registry service connection** (`dockcon1234`) in Azure DevOps Project Settings
- Linked the service connection to the Azure AD app registration, enabling the pipeline to authenticate securely against Azure resources

### 4. CI/CD Pipeline (Azure Pipelines)
- Built a pipeline (`Docker-CI`) with a **buildAndPush** task configured to:
  - Use the `dockcon1234` service connection
  - Build the image from the repository `Dockerfile`
  - Push the image to the `sample` repository in Azure Container Registry
  - Tag each build with `$(Build.BuildId)` for traceable, versioned releases
- Verified a successful pipeline run (**#121**) — all pipeline stages (Initialize job, Checkout, Build & Push, Finalize job, Report build status) completed successfully

### 5. Image Verification in ACR
- Confirmed the pushed image in the **`sample`** repository within Azure Container Registry, with build tag **121** and digest recorded
- Enabled the **admin user** on the registry and reviewed access keys for authentication with downstream services

### 6. Deployment to Azure App Service (Web App for Containers)
- Created an **App Service Web App** (`dockhtml`) with:
  - **Publish**: Container
  - **Operating System**: Linux
  - Resource group `RG_CR`, region Korea South
- Configured the app's **Deployment Center** to pull the container image directly from Azure Container Registry:
  - Image source: **Azure Container Registry**
  - Registry: `Demohtml`
  - Authentication: **Admin Credentials**
  - Image: `sample`, Image tag: `121`
  - Port: `80`
- Verified the live website in-browser at the App Service's default hostname (`*.azurewebsites.net`)

## 🛠️ Tech Stack

| Category | Tools |
|---|---|
| Web Server | Nginx |
| Containerisation | Docker |
| Source Control | Azure Repos (Git) |
| CI/CD | Azure Pipelines |
| Identity & Security | Azure Active Directory (Entra ID), App Registration, Client Secrets, RBAC (IAM) |
| Container Registry | Azure Container Registry (ACR) |
| Compute / Hosting | Azure App Service (Linux, Web App for Containers) |

## 📂 Project Structure

```
Docker1/
├── css/                  # Stylesheets
├── fonts/                # Font assets
├── img/                  # Images
├── js/                   # JavaScript files
├── Kubernetes/           # Kubernetes-related configuration (future orchestration)
├── owl-carousel/         # Carousel plugin assets
├── index.html            # Static website homepage
├── DockerFile             # Container build definition (Nginx-based)
└── README.md
```

## ⚙️ Pipeline Flow

```
Developer pushes code to Azure Repos
        ↓
Azure Pipelines (Docker-CI) triggers
        ↓
Authenticates via Docker Registry service connection (Azure AD app + client secret)
        ↓
Docker image built from Dockerfile (Nginx base)
        ↓
Image pushed to Azure Container Registry (tagged with Build ID)
        ↓
Azure App Service (Linux container) pulls the image from ACR
        ↓
Website live and accessible via the App Service hostname
```

## 🔐 Security Approach

- Used a **dedicated Azure AD app registration** rather than personal or admin credentials for pipeline authentication
- Authenticated with a **client secret**, scoped for pipeline use only
- Applied the **principle of least privilege** by assigning the **Contributor** role at the required scope, rather than Owner
- Reviewed **Container Registry access keys** separately, understanding the difference between registry-level admin credentials and pipeline identity credentials

## 🎯 Why This Project

This project was built to demonstrate practical, in-demand skills for **Cloud Engineer, DevOps Engineer, and Cloud Security Engineer** roles in the Australian market, including:

- Configuring Azure identity and access management (Azure AD, RBAC, service principals)
- Building secure CI/CD pipelines in Azure DevOps
- Working with Azure Container Registry and Azure App Service for Linux containers
- Understanding the full path from source code to a live, publicly accessible containerised web application
- Applying security-conscious practices (least privilege, scoped credentials) rather than default broad access

## 🖼️ Screenshots Reference

- Dockerfile in Azure Repos (`Docker1`)
- Azure AD app registration and client secret creation
- IAM role assignment (Contributor role to the registered app)
- Azure DevOps service connection (`dockcon1234`)
- Azure Pipelines `Docker-CI` build configuration and successful pipeline run (#121)
- Verified image in the ACR `sample` repository, tag 121
- Container Registry access keys (admin user enabled)
- Azure App Service creation (Linux, Container publish option)
- App Service Deployment Center configured to pull from ACR (image `sample`, tag `121`)
- Live website verified in-browser via the App Service hostname

## 📄 License

This project is open source and available for learning and portfolio purposes.

## 🙋 Contact

If you'd like to discuss this project, my Azure cloud security setup, or potential DevOps/Cloud opportunities, feel free to connect via GitHub or LinkedIn.
