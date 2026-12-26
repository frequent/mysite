# Programming Rules

Add examples as development proceeds. Examples may be subjective; discuss why something is good or bad before turning it into a rule.

## Rule: Keep it simple - Don't add complexity if not required and ask first if you think it is required.

### Good examples:

- Fonts, images and libraries are served from the same server the site is hosted on.
- Don't introduce anything that requires complex dependency trees (I was once told, it's called "downloading half the internet for no reason"), which can be a big security surface.

### Bad examples:

- Fonts are pulled from Google Fonts and images from a 3rd party site that may not be available.
