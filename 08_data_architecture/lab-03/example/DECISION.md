# Decision: which machine answers the field questions

## The job

A board in the field reads a sensor and answers short questions about it: is this reading a fault, what does this log line say. A person in the field waits for the answer.

## Machines

- laptop-a and laptop-b: our two team laptops, measured with the kit's bench script.
- pi5-class: the Pi 5 rows from the class's shared table.
- Jetson: not measured; no row in the class table yet.

## Alternatives

- Run the model on the Pi 5 in the field, and let it sleep between questions.
- Keep the Pi 5 awake all day, so no question waits for a load.
- Send the question back to a laptop at the base over the network.

## Reason

Warm, the Pi 5 writes 4.58 word-pieces a second against 30.4 on laptop-a. A one-word fault answer is fine at that speed; a two-sentence explanation takes several seconds. So the Pi answers the short fault and classify questions, and the laptop writes the daily summary.

## Cold start

After the board sleeps, the first answer on the Pi 5 took 25.01 s in our class rows, against 5.52 s on laptop-a. A frost alarm cannot wait that long, so the board that answers alarms stays awake.
