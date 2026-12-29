export interface RecoverStatus {
  eaten: boolean;
  water: boolean;
  shower: boolean;
  outside: boolean;
  nearPeople: boolean;
  moodIsDriver: boolean;
  symptoms: string[];
}

export const EMPTY_STATUS: RecoverStatus = {
  eaten: false,
  water: false,
  shower: false,
  outside: false,
  nearPeople: false,
  moodIsDriver: false,
  symptoms: [],
};

export const RED_FLAGS = [
  "Severe weakness",
  "Dizziness or fainting",
  "Chest pain",
  "Trouble breathing",
  "Confusion",
  "Can't keep fluids down",
];

export const MEDICAL_LINE =
  "This needs care now, not a plan. Head to your campus health center or urgent care, or call someone who can take you. If it's severe, call 911.";

export interface Step {
  title: string;
  detail: string;
}

export const isRedFlag = (status: RecoverStatus) =>
  status.symptoms.some((s) => RED_FLAGS.includes(s));

/** The reset for the next hour or two. Body first (water, food, shower, outside),
 *  then people if mood is the driver, then one small task. */
export function protocolSteps(status: RecoverStatus): Step[] {
  const steps: Step[] = [];
  if (!status.water)
    steps.push({
      title: "Drink a full glass of water",
      detail: "Start here. Everything else gets easier once you're not running dry.",
    });
  if (!status.eaten)
    steps.push({
      title: "Eat something real",
      detail: "Your body is running on less than it needs. The easiest real food nearby counts.",
    });
  if (!status.shower)
    steps.push({
      title: "Shower: a reset, not a chore",
      detail: "Warm water, then clean clothes. A hard line between before and after.",
    });
  if (!status.outside)
    steps.push({
      title: "15 to 25 minutes outside",
      detail: "Daylight and a short walk. No pace, no distance, just out and back.",
    });
  if (status.moodIsDriver && !status.nearPeople)
    steps.push({
      title: "Be near people for 15 minutes",
      detail:
        "You can be 4/10 and still belong in the room. Join someone, no performance required.",
    });
  steps.push({
    title: "One small, concrete thing",
    detail: "Pick the smallest real task you can finish. Finishing it is the point, not the size.",
  });
  return steps;
}
