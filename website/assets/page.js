// Shows the exact number for the keyhole under the mouse or finger. The page works without it.
const tip = document.getElementById("tip");
const help = tip.textContent;
const table = document.querySelector(".hours");

table.addEventListener("pointerover", (event) => {
  const hour = event.target.closest("[data-tip]");
  tip.textContent = hour ? hour.dataset.tip : help;
});
table.addEventListener("pointerleave", (event) => {
  // A finger always leaves the screen, so keep the number until the next tap
  if (event.pointerType === "mouse") tip.textContent = help;
});
