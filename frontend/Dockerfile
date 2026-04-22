
# Stage 1: Build
FROM node:18-alpine as build
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
# Build argument for API URL (Injected during build)
ARG VITE_API_BASE_URL
ARG VITE_CLERK_PUBLISHABLE_KEY

# Make sure .env doesn't override this if valid
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
ENV VITE_CLERK_PUBLISHABLE_KEY=$VITE_CLERK_PUBLISHABLE_KEY

RUN npm run build

# Stage 2: Serve
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
# Default Nginx config usually works for simple static/SPA, 
# but for React Router we might need a custom conf to redirect 404 to index.html.
# Let's add a simple config.
RUN echo 'server { \
    listen 8080; \
    server_name localhost; \
    location / { \
    root /usr/share/nginx/html; \
    index index.html index.htm; \
    try_files $uri $uri/ /index.html; \
    } \
    }' > /etc/nginx/conf.d/default.conf

EXPOSE 8080
# Nginx runs on port 80 by default, changing to 8080 for Cloud Run standard
# (though Cloud Run can route to 80 too, 8080 is conventional container port)
CMD ["nginx", "-g", "daemon off;"]
