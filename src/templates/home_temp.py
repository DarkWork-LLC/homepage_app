template_content = """{% extends "base.html" %}

{% block title %}Dark Work, LLC - Home{% endblock %}

{% block content %}
    <section class="hero">
        <div class="hero-content">
            <h1>Welcome to Dark Work, LLC</h1>
            <p>Dark Work, LLC is a leading computer software and services company, dedicated to innovative solutions in mobile and web applications.</p>
            <p class="hero-tagline">"A true pinnacle of society"</p>
        </div>
    </section>
    
    <section class="about">
        <h2>About Us</h2>
        <p style="text-align: center; max-width: 800px; margin: 0 auto;">
            At Dark Work, LLC, we believe in pushing the boundaries of technology to create solutions that matter.
            Our team of dedicated engineers and designers work tirelessly to deliver cutting-edge applications 
            that combine security, performance, and beautiful user experiences.
        </p>
    </section>
    
    <section class="products">
        <h2>Our Products</h2>
        <div class="product-grid">
        {% for project in projects %}
            <div class="product-card">
                <h3><a href="/{{ project }}">{{ project }}</a></h3>
                <p>{{ project_descriptions[project] }}</p>
            </div>
        {% endfor %}
        </div>
    </section>
    
    <section class="about" style="text-align: center;">
        <h2>Why Choose Dark Work, LLC?</h2>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 2rem; margin-top: 2rem;">
            <div>
                <h3 style="font-size: 2rem; margin-bottom: 1rem;">🛡️</h3>
                <h3>Security First</h3>
                <p>Every application is built with security as a foundational principle, not an afterthought.</p>
            </div>
            <div>
                <h3 style="font-size: 2rem; margin-bottom: 1rem;">⚡</h3>
                <h3>Performance</h3>
                <p>Optimized code and efficient algorithms ensure our apps run smoothly on any device.</p>
            </div>
            <div>
                <h3 style="font-size: 2rem; margin-bottom: 1rem;">🎨</h3>
                <h3>Beautiful Design</h3>
                <p>Intuitive interfaces and stunning visuals make our applications a joy to use.</p>
            </div>
            <div>
                <h3 style="font-size: 2rem; margin-bottom: 1rem;">🌐</h3>
                <h3>Cross-Platform</h3>
                <p>Built with Flutter for seamless experiences across mobile, desktop, and web platforms.</p>
            </div>
        </div>
    </section>
{% endblock %}"""
with open('src/templates/home.html', 'w') as f:
    f.write(template_content)
print("Home template written from scratch")
