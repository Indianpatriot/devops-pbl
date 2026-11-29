# Stage 1: Build the static React bundle using Node
FROM node:22-alpine AS build
WORKDIR /app

# Copy package files first so Docker caches npm install if dependencies don't change
COPY package*.json ./
RUN npm ci

# Copy the rest of the frontend source and build dist/
COPY . .
RUN npm run build

# Stage 2: Serve the built static files with lightweight Nginx
FROM nginx:alpine

# Copy custom Nginx config with SPA try_files fallback
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy only the compiled dist/ folder from the build stage
COPY --from=build /app/dist /usr/share/nginx/html

# Expose HTTP port 80 inside the container
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]

