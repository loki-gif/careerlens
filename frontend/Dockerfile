FROM node:24-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202 AS build
WORKDIR /ui
COPY frontend/package*.json ./
RUN --mount=type=cache,target=/root/.npm npm ci --no-fund --no-audit
COPY frontend/index.html frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/src/ src/
COPY frontend/public/ public/
RUN npm run build

FROM nginx:stable-alpine@sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce
COPY frontend/nginx.conf /etc/nginx/nginx.conf
COPY --from=build /ui/dist/ /site/
USER nginx
HEALTHCHECK --start-period=15s --interval=10s --timeout=5s --retries=10 \
  CMD wget -q -T 3 -O /dev/null http://127.0.0.1:8080/ && wget -q -T 3 -O /dev/null http://127.0.0.1:8080/ready
ENTRYPOINT ["nginx","-g","daemon off;"]
