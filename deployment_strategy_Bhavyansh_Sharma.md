# Deployment Strategy – Project Guardian 2.0

## What We Want to Achieve
We need to deploy the **PII Detector & Redactor** such that:

- No sensitive customer info (PII) leaks anywhere.  
- Detection and redaction happen fast enough to not slow things down.  
- The system can scale to handle lots of API calls and logs.  
- It fits nicely into Flixkart’s existing setup without too much hassle.  

---

## Deployment Options We Thought About

### 1. DaemonSet on Kubernetes Nodes
- **How it works:** Run a daemon on each node to watch over logs and API traffic.  
- **Good Stuff:** Covers pretty much everything on that node.  
- **Downside:** Hard to guarantee consistent redaction across all services on the node.  

---

### 2. Sidecar Container Pattern
- **How it works:** Run a sidecar container with each microservice to handle redaction locally.  
- **Good Stuff:** Tailored per service, easy to tweak.  
- **Downside:** Uses up more resources, more overhead per service.  

---

### 3. API Gateway Plugin (Our Pick)
- **How it works:** Add the detector as a plugin to the API Gateway (like Kong, NGINX, or Apigee).  
- **Pros:**  
  - One place to enforce PII removal before data hits internal services.  
  - Easy to roll out and scale across the whole platform.  
  - Keeps redaction consistent for every endpoint.  
  - Fast processing with streaming capabilities.  
- **Cons:** Requires the gateway to support plugins.  

---

### 4. Hook Into Internal Data Pipelines
- **How it works:** Plug the redactor into log pipelines (Kafka, Fluentd, Logstash).  
- **Pros:** Stops PII getting stored in clear text.  
- **Cons:** Doesn’t protect real-time API data, only stored logs.  

---

## Our Recommended Approach: Hybrid Deployment
To cover all bases, here’s what we suggest:

### 1. API Gateway Plugin
- Run the detector right at the ingress point, sanitizing incoming and outgoing traffic.  
- Makes sure customer data never reaches internal services or unprotected logs.  

### 2. Log Sanitization Daemon
- A background daemon that works with the log collectors (Fluentd, ELK etc) to clean existing and system logs.  
- Keeps PII from sitting in plain text anywhere long term.  

### 3. Sidecar for Sensitive Services
- Use sidecars for services that deal with the riskiest data — payments, KYC, refunds.  
- Adds another security layer where it counts most.  

---

## Deployment Architecture Overview

```text
[ Client Apps ] 
      |
      v
[ API Gateway + PII Detector Plugin ]
      |
      v
[ Microservices Layer ] 
   |             |
   v             v
[ Sidecars ]   [ Normal Services ]
      |
      v
[ Log Collector (Fluentd / Kafka) ]
      |
      v
[ PII Sanitizer Daemon ] ---> [ Data Lake / SIEM / Monitoring ]
