import { defineRailway, github, project, service } from "railway/iac";
// This repository manages only its own resources in the environment. Other
// repositories export their own partial name.
// See https://docs.railway.com/infrastructure-as-code#multi-repo-projects
export const partial = "CommuteX";
export default defineRailway(() => {
  const CommuteX = service("CommuteX", {
    source: github("wahidhasan-75/CommuteX", { branch: "deploy/railway", upstreamUrl: "https://github.com/wahidhasan-75/CommuteX" }),
    build: { buildEnvironment: "V3", builder: "DOCKERFILE", dockerfilePath: "Dockerfile" },
    start: "sh start.sh",
    healthcheck: "/health/",
    healthcheckTimeout: 120,
    replicas: { "iad": 1 },
  });

  return project("cooperative-rebirth", {
    variables: { managed: false },
    resources: [CommuteX],
  });
});
