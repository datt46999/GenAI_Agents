import os
import schedule
import time
from dotenv import load_dotenv
from datetime import datetime
from IPython.display import Image, display

from langchain_core.runnables.graph import MermaidDrawMethod

load_dotenv()


from graph import create_graph


from typing import Dict

app = create_graph()



def run_weather_emergency_system(city: str):
    """Initialize and run the weather emergency system for a given city"""
    initial_state = {
        "city": city,
        "weather_data": {},
        "disaster_type": "",
        "severity": "",
        "response": "",
        "messages": [],
        "alerts": [],
        "social_media_reports": [],
        "human_approved": False
    }

    try:
        result = app.invoke(initial_state)
        print(f"Completed weather check for {city}")
        print("\n===== Response Plan =====")
        print(result["response"])                 # pick the field from the result
        return result
    except Exception as e:
        print(f"Error running weather emergency system: {str(e)}")


def main():
    """Main function to run the weather emergency system"""
    # Set up environment variables
  

    def scheduled_check():
        """Function to perform scheduled checks for multiple cities"""
        cities = ['VietNam', 'HoChiMinh']  # Add more cities as needed
        print(f"\nStarting scheduled check at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        for city in cities:
            try:
                print(f"\nChecking weather conditions for {city}...")
                run_weather_emergency_system(city)
                time.sleep(2)  # Brief pause between cities
            except Exception as e:
                print(f"Error checking {city}: {str(e)}")

    # Schedule checks every hour
    schedule.every(1).minute.do(scheduled_check)
    print("Weather Emergency Response System started.")
    print("Monitoring scheduled for every minute.")

    while True:
        try:
            schedule.run_pending()
            time.sleep(1)
        except KeyboardInterrupt:
            print("\nShutting down Weather Emergency Response System...")
            break
        except Exception as e:
            print(f"Error in main loop: {str(e)}")
            time.sleep(1)

if __name__ == "__main__":
    main()

    # png = app.get_graph().draw_mermaid_png(draw_method=MermaidDrawMethod.API)
    

    # with open("graph.png", "wb") as f:
    #     f.write(png)
    # print("Saved graph.png")