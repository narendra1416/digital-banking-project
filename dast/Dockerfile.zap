
FROM ghcr.io/zaproxy/zaproxy:stable

# Install required passive scanning add-on
RUN zap.sh -cmd -addoninstall pscanrulesBeta

# Verify installed add-on
RUN zap.sh -cmd -addonlist
