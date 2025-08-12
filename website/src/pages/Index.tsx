import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  HelpCircle,
  Clock,
  Calendar as CalendarIcon,
  Bot,
  FileText,
  ArrowRight,
  MessageCircle,
} from "lucide-react";
import LiveKitWidget from "@/components/ai_avatar/LiveKitWidget";

// Image imports removed as they were placeholders.

// Add custom keyframes for animations
const customStyles = `
  @keyframes slideInUp {
    from {
      opacity: 0;
      transform: translateY(30px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }
  
  @keyframes float {
    0%, 100% {
      transform: translateY(0px);
    }
    50% {
      transform: translateY(-10px);
    }
  }
`;

// Inject styles
if (typeof document !== 'undefined') {
  const styleElement = document.createElement('style');
  styleElement.textContent = customStyles;
  document.head.appendChild(styleElement);
}

const Index = () => {
  const [activeSection, setActiveSection] = useState("home");
  const navigate = useNavigate();
  const [isVisible, setIsVisible] = useState(false);
  const [showAIAssistant, setShowAIAssistant] = useState(false);
  const [featuresInView, setFeaturesInView] = useState(false);

  useEffect(() => {
    setIsVisible(true);
  }, []);

  const scrollToSection = (sectionId: string) => {
    setActiveSection(sectionId);
    const element = document.getElementById(sectionId);
    if (element) {
      element.scrollIntoView({ behavior: "smooth" });
    }
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Navigation */}
      <nav className="fixed top-0 left-0 right-0 z-50 bg-black/95 backdrop-blur-md border-b border-yellow-400/20">
        <div className="container mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="text-2xl font-bold bg-gradient-to-r from-yellow-400 to-yellow-300 bg-clip-text text-transparent">
              SmartStudy Hub
            </div>
            <div className="hidden md:flex items-center space-x-8">
              {[
                { id: "home", label: "Home" },
                { id: "features", label: "Features" },
                { id: "contact", label: "Contact" },
              ].map((item) => (
                <button
                  key={item.id}
                  onClick={() => scrollToSection(item.id)}
                  className={`text-sm font-medium transition-colors hover:text-yellow-400 ${
                    activeSection === item.id ? "text-yellow-400" : "text-white"
                  }`}
                >
                  {item.label}
                </button>
              ))}
            </div>
            <Button className="bg-yellow-400 text-black hover:bg-yellow-300 transition-colors" size="sm" onClick={() => scrollToSection("features")}>Get Started</Button>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section id="home" className="relative h-screen flex items-center justify-center overflow-hidden bg-black">
        {/* Floating Animation Elements */}
        <div className="absolute inset-0">
          <div className="absolute top-20 left-10 w-4 h-4 bg-yellow-400 rounded-full animate-bounce" style={{animationDelay: '0s'}}></div>
          <div className="absolute top-40 right-20 w-6 h-6 bg-yellow-300 rounded-full animate-pulse" style={{animationDelay: '1s'}}></div>
          <div className="absolute bottom-40 left-20 w-3 h-3 bg-yellow-500 rounded-full animate-ping" style={{animationDelay: '2s'}}></div>
          <div className="absolute top-60 left-1/3 w-5 h-5 bg-yellow-400 rounded-full animate-bounce" style={{animationDelay: '0.5s'}}></div>
          <div className="absolute bottom-60 right-1/3 w-4 h-4 bg-yellow-300 rounded-full animate-pulse" style={{animationDelay: '1.5s'}}></div>
          <div className="absolute top-80 right-10 w-3 h-3 bg-yellow-500 rounded-full animate-ping" style={{animationDelay: '2.5s'}}></div>
          
          {/* Floating geometric shapes */}
          <div className="absolute top-32 right-1/4 w-8 h-8 border-2 border-yellow-400 rotate-45 animate-spin" style={{animationDuration: '8s'}}></div>
          <div className="absolute bottom-32 left-1/4 w-6 h-6 border-2 border-yellow-300 rotate-12 animate-spin" style={{animationDuration: '6s', animationDirection: 'reverse'}}></div>
          <div className="absolute top-1/2 left-10 w-10 h-10 border-2 border-yellow-500 rounded-full animate-pulse" style={{animationDelay: '1s'}}></div>
        </div>

        <div className={`relative z-10 text-center text-white px-6 max-w-4xl mx-auto ${
          isVisible ? "animate-fade-in" : "opacity-0"
        }`}>
          <h1 className="text-5xl md:text-7xl font-bold mb-6">
            Welcome to
            <span className="block bg-gradient-to-r from-yellow-400 to-yellow-300 bg-clip-text text-transparent">
              SmartStudy Hub
            </span>
          </h1>
          <p className="text-xl md:text-2xl mb-8 text-white/90">
            An all-in-one student productivity platform to make learning smarter, faster, and more organized.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Button className="bg-yellow-400 text-black hover:bg-yellow-300 transition-all duration-300 hover:scale-105" size="xl" onClick={() => scrollToSection("features")}>
              Explore Features <ArrowRight className="ml-2" />
            </Button>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="py-20 px-6 bg-white">
        <div className="container mx-auto max-w-6xl">
          <div className="text-center mb-16 animate-slide-up">
            <h2 className="text-4xl md:text-5xl font-bold mb-4 text-black">Our Features</h2>
            <p className="text-xl text-gray-600 max-w-2xl mx-auto">
              Everything you need to succeed in your studies, all in one place.
            </p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
            {[
              {
                title: "Doubt Clarifier",
                icon: HelpCircle,
                description: "Instant AI-powered answers to any academic question. Get context-aware and example-rich responses.",
                color: "from-yellow-400 to-orange-400",
                bgPattern: "dots"
              },
              {
                title: "Pomodoro Timer",
                icon: Clock,
                description: "Boost your focus with customizable work and rest cycles. Track your productivity with daily statistics.",
                color: "from-yellow-300 to-yellow-500",
                bgPattern: "circles"
              },
              {
                title: "Notion Scheduling",
                icon: CalendarIcon,
                description: "Plan and sync your daily study tasks with your Notion workspace. Prioritize tasks with color-coding.",
                color: "from-amber-400 to-yellow-400",
                bgPattern: "grid"
              },
              {
                title: "Test Tutor (Telegram)",
                icon: Bot,
                description: "An adaptive quiz bot that uses spaced repetition to improve retention. Get quizzes on your weak areas.",
                color: "from-yellow-500 to-amber-500",
                bgPattern: "waves"
              },
              {
                title: "Lecture-to-Flashcard",
                icon: FileText,
                description: "Convert PDF lectures or YouTube videos into Anki-compatible flashcard decks instantly.",
                color: "from-yellow-400 to-yellow-600",
                bgPattern: "triangles"
              },
               {
                title: "AI Avatar Tutor",
                icon: Bot,
                description: "Interact with an AI avatar tutor for a personalized learning experience.",
                color: "from-amber-300 to-yellow-400",
                bgPattern: "hexagons"
              }
            ].map((feature, index) => {
              const getBackgroundPattern = (pattern) => {
                switch(pattern) {
                  case 'dots':
                    return 'radial-gradient(circle at 25% 25%, rgba(255, 255, 255, 0.2) 2px, transparent 2px), radial-gradient(circle at 75% 75%, rgba(255, 255, 255, 0.2) 2px, transparent 2px)';
                  case 'circles':
                    return 'radial-gradient(circle at 50% 50%, rgba(255, 255, 255, 0.1) 20px, transparent 20px)';
                  case 'grid':
                    return 'linear-gradient(rgba(255, 255, 255, 0.1) 1px, transparent 1px), linear-gradient(90deg, rgba(255, 255, 255, 0.1) 1px, transparent 1px)';
                  case 'waves':
                    return 'repeating-linear-gradient(45deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.1) 10px, transparent 10px, transparent 20px)';
                  case 'triangles':
                    return 'conic-gradient(from 0deg at 50% 50%, rgba(255, 255, 255, 0.1) 0deg, transparent 60deg, rgba(255, 255, 255, 0.1) 120deg, transparent 180deg)';
                  case 'hexagons':
                    return 'radial-gradient(circle at 30% 30%, rgba(255, 255, 255, 0.2) 8px, transparent 8px), radial-gradient(circle at 70% 70%, rgba(255, 255, 255, 0.2) 8px, transparent 8px)';
                  default:
                    return 'none';
                }
              };
              
              return (
                <Card 
                  key={index} 
                  className="overflow-hidden shadow-lg hover:shadow-2xl transition-all duration-500 group bg-white border-2 border-gray-100 hover:border-yellow-400 transform hover:-translate-y-2 hover:rotate-1"
                  style={{
                    animationDelay: `${index * 0.1}s`,
                    animation: 'slideInUp 0.6s ease-out forwards'
                  }}
                >

                  
                  <CardContent className="p-6 relative">
                    {/* Animated border line */}
                    <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-yellow-400 to-transparent transform scale-x-0 group-hover:scale-x-100 transition-transform duration-500"></div>
                    
                    <div className="flex items-center mb-4">
                      <div className="relative mr-3">
                        <feature.icon className="h-7 w-7 text-yellow-600 group-hover:text-yellow-500 transition-colors duration-300" />
                        {/* Icon background circle */}
                        <div className="absolute -inset-2 bg-yellow-100 rounded-full opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>
                      </div>
                      <h3 className="text-2xl font-bold text-black group-hover:text-gray-800 transition-colors duration-300">{feature.title}</h3>
                    </div>
                    
                    <p className="text-gray-600 mb-6 leading-relaxed group-hover:text-gray-700 transition-colors duration-300">{feature.description}</p>
                    
                    <Button className="w-full bg-black text-yellow-400 hover:bg-gray-800 hover:text-yellow-300 transition-all duration-300 transform hover:scale-105 relative overflow-hidden group/btn">
                      <span className="relative z-10">Learn More</span>
                      {/* Button shine effect */}
                      <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/10 to-transparent transform -skew-x-12 -translate-x-full group-hover/btn:translate-x-full transition-transform duration-700"></div>
                    </Button>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      {/* Contact */}
      <section id="contact" className="py-20 px-6 bg-black">
        <div className="container mx-auto max-w-4xl">
          <div className="text-center mb-16 animate-slide-up">
            <h2 className="text-4xl md:text-5xl font-bold mb-4 text-white">Contact Us</h2>
            <p className="text-xl text-gray-300 max-w-2xl mx-auto">
              Have questions or feedback? We'd love to hear from you.
            </p>
          </div>

          <Card className="shadow-lg bg-white border-2 border-yellow-400">
            <CardContent className="p-8">
              <form className="space-y-4">
                <div className="grid md:grid-cols-2 gap-4">
                  <Input placeholder="Name" className="border-gray-300 focus:border-yellow-400" />
                  <Input placeholder="Email" type="email" className="border-gray-300 focus:border-yellow-400" />
                </div>
                <Input placeholder="Subject" className="border-gray-300 focus:border-yellow-400" />
                <Textarea placeholder="Your Message" rows={5} className="border-gray-300 focus:border-yellow-400" />
                <Button type="submit" className="w-full bg-yellow-400 text-black hover:bg-yellow-300 transition-colors">Send Message</Button>
              </form>
            </CardContent>
          </Card>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-black border-t border-yellow-400/20">
        <div className="container mx-auto px-6 py-8">
          <div className="text-center text-gray-300 text-sm">
            &copy; {new Date().getFullYear()} SmartStudy Hub. All rights reserved.
          </div>
        </div>
      </footer>

      {/* AI Assistant Toggle & Widget */}
      <div className="fixed bottom-6 right-6 z-50">
        {!showAIAssistant ? (
          <Button 
            className="bg-yellow-400 text-black hover:bg-yellow-300 rounded-full shadow-lg hover:shadow-xl transition-all duration-300 hover:scale-105 flex items-center gap-2 px-6 py-3"
            size="lg"
            onClick={() => {
            console.log('AI Tutor button clicked');
            setShowAIAssistant(true);
          }}
          >
            <MessageCircle className="h-5 w-5" />
            <span className="font-medium">Talk to AI Tutor</span>
          </Button>
        ) : (
          <div className="w-full max-w-2xl bg-white rounded-lg shadow-2xl overflow-hidden flex flex-col">
            <LiveKitWidget setShowSupport={setShowAIAssistant} />
          </div>
        )}
      </div>
    </div>
  );
};

export default Index;